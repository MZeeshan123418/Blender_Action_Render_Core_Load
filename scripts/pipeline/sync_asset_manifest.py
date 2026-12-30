#!/usr/bin/env python3
"""Refresh local file inventories and Git-compatible blob hashes in assets/manifest.json.

Run after acquisition and after Blender optimization:
  python3 scripts/pipeline/sync_asset_manifest.py --assets .render-assets/assets

The hash is Git's blob SHA-1 (SHA-1 of "blob <size>\\0" plus file bytes), so it matches
GitHub tree/blob object IDs. Source checksums from providers remain in the separate md5 field.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath


ASSET_TYPES = {"hdri", "textures", "models", "fonts"}


def safe_path(root: Path, relative: str) -> Path:
    rel = PurePosixPath(relative)
    if rel.is_absolute() or not rel.parts or ".." in rel.parts:
        raise ValueError(f"unsafe manifest path: {relative!r}")
    candidate = root / Path(*rel.parts)
    if candidate.is_symlink():
        raise ValueError(f"symlinks are not allowed in the asset catalog: {relative!r}")
    target = candidate.resolve()
    if root.resolve() not in target.parents:
        raise ValueError(f"path escapes asset root: {relative!r}")
    return target


def file_git_blob_sha1(path: Path) -> str:
    size = path.stat().st_size
    digest = hashlib.sha1()
    digest.update(f"blob {size}\0".encode("ascii"))
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def refresh_record(root: Path, record: dict) -> dict:
    asset_type = record.get("type")
    asset_id = record.get("id")
    if asset_type not in ASSET_TYPES or not isinstance(asset_id, str) or not asset_id:
        raise ValueError(f"invalid asset identity: {asset_type!r}/{asset_id!r}")

    if asset_type == "fonts":
        files = list(record.get("files", []))
        source_files = list(record.get("source_files", files))
        derived_files = list(record.get("derived_files", []))
        license_files = list(record.get("license_files", []))
    else:
        folder = safe_path(root, f"{asset_type}/{asset_id}")
        if not folder.is_dir():
            raise ValueError(f"missing asset directory: {asset_type}/{asset_id}")
        discovered = sorted(
            path for path in folder.rglob("*")
            if path.is_file()
            and not path.name.endswith((".part", ".tmp"))
            and ".git" not in path.parts
        )
        files = [path.relative_to(root).as_posix() for path in discovered]
        derived_files = [
            rel for rel in files
            if rel.endswith("_lite.glb") or rel.endswith("_optimized.glb")
        ]
        source_files = [rel for rel in files if rel not in derived_files]
        license_files = list(record.get("license_files", []))

    if not files:
        raise ValueError(f"{asset_type}/{asset_id} has no tracked asset files")
    if set(source_files) | set(derived_files) != set(files):
        raise ValueError(f"{asset_type}/{asset_id}: source/derived lists do not cover files")

    all_hashed = sorted(set(files) | set(license_files))
    git_hashes = {}
    file_sizes = {}
    for relative in all_hashed:
        path = safe_path(root, relative)
        if not path.is_file():
            raise ValueError(f"manifest file is missing: {relative}")
        git_hashes[relative] = file_git_blob_sha1(path)
        file_sizes[relative] = path.stat().st_size

    record = dict(record)
    record["schema_version"] = "2.0"
    record["files"] = sorted(set(files))
    record["source_files"] = sorted(set(source_files))
    record["derived_files"] = sorted(set(derived_files))
    record["license_files"] = sorted(set(license_files))
    record["git_blob_sha1"] = git_hashes
    record["file_sizes"] = file_sizes
    record["size"] = sum(file_sizes[path] for path in record["source_files"])
    record["derived_size_bytes"] = sum(file_sizes[path] for path in record["derived_files"])
    return record


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", default="assets")
    parser.add_argument("--manifest", default="")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()

    root = Path(args.assets).resolve()
    manifest_path = Path(args.manifest) if args.manifest else root / "manifest.json"
    if not manifest_path.is_file():
        parser.error(f"manifest not found: {manifest_path}")

    with manifest_path.open("r", encoding="utf-8") as handle:
        records = json.load(handle)
    if not isinstance(records, list) or not records:
        parser.error("asset manifest must be a non-empty JSON array")

    refreshed = []
    errors = []
    for record in records:
        try:
            refreshed.append(refresh_record(root, record))
        except Exception as exc:
            errors.append(f"{record.get('type')}/{record.get('id')}: {exc}")
    if errors:
        for error in errors:
            print(f"ASSET SYNC ERROR: {error}")
        return 2

    if args.check:
        if refreshed != records:
            print("ASSET MANIFEST STALE: run sync_asset_manifest.py to refresh hashes and sizes")
            return 1
        print(f"ASSET MANIFEST OK: {len(refreshed)} records")
        return 0

    temporary = manifest_path.with_name(manifest_path.name + ".part")
    with temporary.open("w", encoding="utf-8") as handle:
        json.dump(refreshed, handle, indent=2, ensure_ascii=False)
        handle.write("\n")
    os.replace(temporary, manifest_path)
    files_count = sum(len(record["files"]) for record in refreshed)
    hashes_count = sum(len(record["git_blob_sha1"]) for record in refreshed)
    print(f"ASSET MANIFEST SYNCED: {len(refreshed)} records, {files_count} files, {hashes_count} Git blob hashes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
