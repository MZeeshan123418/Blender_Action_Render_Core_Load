#!/usr/bin/env python3
"""Validate the complete asset catalog, provenance and byte-level integrity."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path, PurePosixPath

ASSET_TYPES = {"hdri", "textures", "models", "fonts"}


def resolve(root: Path, relative: str) -> Path:
    rel = PurePosixPath(relative)
    if rel.is_absolute() or not rel.parts or ".." in rel.parts:
        raise ValueError(f"unsafe relative path: {relative!r}")
    candidate = root / Path(*rel.parts)
    if candidate.is_symlink():
        raise ValueError(f"symlinks are not allowed: {relative!r}")
    target = candidate.resolve()
    if root.resolve() not in target.parents:
        raise ValueError(f"path escapes asset root: {relative!r}")
    return target


def digest(path: Path, algorithm: str) -> str:
    h = hashlib.new(algorithm)
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def git_blob_digest(path: Path) -> str:
    h = hashlib.sha1()
    h.update(f"blob {path.stat().st_size}\0".encode("ascii"))
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def validate(root: Path, manifest_path: Path, catalog_path: Path,
             require_fonts: bool = False) -> list[str]:
    errors: list[str] = []
    with manifest_path.open("r", encoding="utf-8") as handle:
        entries = json.load(handle)
    with catalog_path.open("r", encoding="utf-8") as handle:
        catalog = json.load(handle)
    if not isinstance(entries, list) or not isinstance(catalog, list):
        return ["asset/catalog manifests must both be JSON arrays"]

    identities = [(entry.get("type"), entry.get("id")) for entry in entries]
    if len(identities) != len(set(identities)):
        errors.append("duplicate type/id records in asset manifest")
    expected = {(entry["type"], entry["id"]) for entry in catalog}
    actual_polyhaven = {
        (kind, asset_id) for kind, asset_id in identities
        if kind in {"hdri", "textures", "models"}
    }
    missing = sorted(expected - actual_polyhaven)
    unexpected = sorted(actual_polyhaven - expected)
    if missing:
        errors.append(f"catalog assets missing from asset manifest: {missing}")
    if unexpected:
        errors.append(f"asset manifest contains entries absent from curated catalog: {unexpected}")

    counts: dict[str, int] = {}
    checked_files = checked_git = checked_md5 = 0
    for entry in entries:
        kind, asset_id = entry.get("type"), entry.get("id")
        counts[kind] = counts.get(kind, 0) + 1
        if kind not in ASSET_TYPES or not isinstance(asset_id, str) or not asset_id:
            errors.append(f"invalid asset record identity: {kind!r}/{asset_id!r}")
            continue
        files = entry.get("files")
        if not isinstance(files, list) or not files:
            errors.append(f"{kind}/{asset_id}: files must be a non-empty list")
            continue
        if len(files) != len(set(files)):
            errors.append(f"{kind}/{asset_id}: duplicate file paths")
        if entry.get("license") not in {
            "CC0 1.0", "CC0", "SIL Open Font License 1.1"
        }:
            errors.append(f"{kind}/{asset_id}: missing or unsupported license record")

        source_files = set(entry.get("source_files", []))
        derived_files = set(entry.get("derived_files", []))
        if source_files & derived_files:
            errors.append(f"{kind}/{asset_id}: source/derived lists overlap")
        if source_files | derived_files != set(files):
            errors.append(f"{kind}/{asset_id}: source_files and derived_files must cover files exactly")

        git_hashes = entry.get("git_blob_sha1") or {}
        sizes = entry.get("file_sizes") or {}
        license_files = entry.get("license_files") or []
        for relative in list(files) + list(license_files):
            try:
                target = resolve(root, relative)
                if not target.is_file():
                    errors.append(f"{kind}/{asset_id}: missing file {relative}")
                    continue
                checked_files += 1
                actual_size = target.stat().st_size
                if relative not in sizes or int(sizes[relative]) != actual_size:
                    errors.append(f"{kind}/{asset_id}: size missing/mismatched for {relative}")
                expected_git = git_hashes.get(relative)
                if not expected_git:
                    errors.append(f"{kind}/{asset_id}: Git blob hash missing for {relative}")
                elif git_blob_digest(target).lower() != str(expected_git).lower():
                    errors.append(f"{kind}/{asset_id}: Git blob SHA-1 mismatch for {relative}")
                else:
                    checked_git += 1
            except Exception as exc:
                errors.append(f"{kind}/{asset_id}: {relative}: {exc}")

        if kind in {"hdri", "textures", "models"}:
            prefix = f"{kind}/{asset_id}/"
            for relative in files:
                if not relative.startswith(prefix):
                    errors.append(f"{kind}/{asset_id}: file is outside its asset folder: {relative}")
            asset_root = root / kind / asset_id
            if asset_root.is_dir():
                observed = set()
                for path in asset_root.rglob("*"):
                    if path.is_symlink():
                        errors.append(f"{kind}/{asset_id}: symlink found: {path}")
                        continue
                    if path.is_file() and not path.name.endswith((".part", ".tmp")):
                        observed.add(path.relative_to(root).as_posix())
                if observed != set(files):
                    unlisted = sorted(observed - set(files))
                    missing_files = sorted(set(files) - observed)
                    errors.append(
                        f"{kind}/{asset_id}: directory inventory mismatch; "
                        f"unlisted={unlisted[:8]}, missing={missing_files[:8]}"
                    )

            upstream_md5 = entry.get("md5") or {}
            for relative, expected_md5 in upstream_md5.items():
                try:
                    target = resolve(asset_root, relative)
                    if not target.is_file():
                        errors.append(f"{kind}/{asset_id}: missing MD5 file {relative}")
                    elif digest(target, "md5").lower() != str(expected_md5).lower():
                        errors.append(f"{kind}/{asset_id}: upstream MD5 mismatch for {relative}")
                    else:
                        checked_md5 += 1
                except Exception as exc:
                    errors.append(f"{kind}/{asset_id}: MD5 path {relative}: {exc}")
            if entry.get("source") == "Poly Haven" and not entry.get("source_page_url"):
                errors.append(f"{kind}/{asset_id}: missing canonical source page")
            if entry.get("source") == "Poly Haven" and not entry.get("license_url"):
                errors.append(f"{kind}/{asset_id}: missing license URL")

        if kind == "fonts":
            if not license_files:
                errors.append(f"fonts/{asset_id}: OFL license text file is required")
            for license_file in license_files:
                try:
                    license_path = resolve(root, license_file)
                    license_text = license_path.read_text(encoding="utf-8").upper()
                    if "SIL OPEN FONT LICENSE" not in license_text:
                        errors.append(f"fonts/{asset_id}: license text is not SIL OFL: {license_file}")
                except Exception as exc:
                    errors.append(f"fonts/{asset_id}: cannot read license file {license_file}: {exc}")
            metadata = entry.get("font_metadata") or {}
            if (metadata.get("embedded_license_name_id") != 13
                    or metadata.get("embedded_license") != "SIL Open Font License 1.1"):
                errors.append(f"fonts/{asset_id}: embedded OpenType license evidence is missing")
            if entry.get("status") == "license_verified_source_provenance_incomplete":
                print(f"NOTE: fonts/{asset_id}: original source URL still needs recovery")

    if require_fonts and counts.get("fonts", 0) < 2:
        errors.append("font catalog is missing one or more bundled fonts")
    print(
        f"ASSET QA: {len(entries)} records, {checked_files} files, "
        f"{checked_git} Git hashes, {checked_md5} upstream MD5 checks"
    )
    print("ASSET TYPES:", json.dumps(counts, sort_keys=True))
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", default="assets")
    parser.add_argument("--manifest", default="")
    parser.add_argument("--catalog", default="")
    parser.add_argument("--require-fonts", action="store_true")
    args = parser.parse_args()
    root = Path(args.assets).resolve()
    manifest = Path(args.manifest) if args.manifest else root / "manifest.json"
    catalog = Path(args.catalog) if args.catalog else Path(__file__).resolve().parent / "manifest.json"
    errors = validate(root, manifest, catalog, require_fonts=args.require_fonts)
    if errors:
        for error in errors:
            print(f"ASSET ERROR: {error}", file=sys.stderr)
        return 2
    print("ASSET QA PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
