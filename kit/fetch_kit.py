#!/usr/bin/env python3
"""Fetch and verify the curated Poly Haven CC0 asset profile.

Usage:
  python3 kit/fetch_kit.py --out assets
  python3 kit/fetch_kit.py --out assets --only models

Every run re-queries source metadata and file checksums. Existing files are kept only
when their bytes match the current upstream MD5. Partial --only runs merge with the
existing manifest and never delete unselected records (including locally curated fonts).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path, PurePosixPath
from typing import Any

API = "https://api.polyhaven.com"
UA = (
    "Blender-Designer-Kit/2.0 "
    "(https://github.com/MZeeshan123418/Blender-Store; asset pipeline)"
)
TEX_MAPS = {"diffuse": "Diffuse", "nor": "nor_gl", "rough": "Rough", "ao": "AO", "height": "Displacement"}


def file_digest(path: Path, algorithm: str = "md5") -> str:
    digest = hashlib.new(algorithm)
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def get_json(path: str, tries: int = 6, timeout: int = 60) -> dict[str, Any]:
    url = API + path
    last_error: Exception | None = None
    for attempt in range(tries):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(request, timeout=timeout) as response:
                value = json.load(response)
            if not isinstance(value, dict):
                raise ValueError(f"expected JSON object from {url}")
            return value
        except Exception as exc:
            last_error = exc
            if attempt + 1 < tries:
                time.sleep(min(5 * (attempt + 1), 30))
    raise RuntimeError(f"Poly Haven API request failed: {url}: {last_error}") from last_error


def safe_relative_path(value: str) -> Path:
    path = PurePosixPath(value)
    if path.is_absolute() or not path.parts or ".." in path.parts:
        raise ValueError(f"unsafe source-relative path: {value!r}")
    return Path(*path.parts)


def fetch(url: str, dest: Path, expected_md5: str, tries: int = 6) -> str:
    if not expected_md5:
        raise ValueError(f"source did not provide an MD5 checksum for {dest.name}")
    expected = expected_md5.lower()
    if dest.is_file() and dest.stat().st_size > 0:
        if file_digest(dest, "md5").lower() == expected:
            return "verified-existing"
        dest.unlink()

    dest.parent.mkdir(parents=True, exist_ok=True)
    partial = dest.with_name(dest.name + ".part")
    last_error: Exception | None = None
    for attempt in range(tries):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(request, timeout=300) as response, partial.open("wb") as output:
                for block in iter(lambda: response.read(1024 * 1024), b""):
                    output.write(block)
            actual = file_digest(partial, "md5").lower()
            if actual != expected:
                raise ValueError(
                    f"MD5 mismatch for {dest}: expected {expected}, received {actual}"
                )
            os.replace(partial, dest)
            return "downloaded"
        except Exception as exc:
            last_error = exc
            partial.unlink(missing_ok=True)
            if attempt + 1 < tries:
                time.sleep(min(15 * (attempt + 1), 90))
    raise RuntimeError(f"download failed for {url}: {last_error}") from last_error


def source_metadata(asset_id: str) -> dict[str, Any]:
    info = get_json(f"/info/{asset_id}")
    return {
        "name": info.get("name"),
        "description": info.get("description"),
        "authors": info.get("authors") or {},
        "categories": info.get("categories") or info.get("category"),
        "tags": info.get("tags") or [],
        "date_published": info.get("date_published"),
        "files_hash": info.get("files_hash"),
        "source_page_url": f"https://polyhaven.com/a/{asset_id}",
        "source_metadata_fetched_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }


def base_record(asset_type: str, entry: dict[str, Any], metadata: dict[str, Any]) -> dict[str, Any]:
    return {
        "schema_version": "2.0",
        "type": asset_type,
        "id": entry["id"],
        "res": entry.get("res", "2k"),
        "source": "Poly Haven",
        "source_asset_id": entry["id"],
        "license": "CC0 1.0",
        "license_url": "https://polyhaven.com/license",
        "authors": metadata["authors"],
        "name": metadata["name"],
        "description": metadata["description"],
        "categories": metadata["categories"],
        "tags": metadata["tags"],
        "date_published": metadata["date_published"],
        "files_hash": metadata["files_hash"],
        "source_page_url": metadata["source_page_url"],
        "source_metadata_fetched_at": metadata["source_metadata_fetched_at"],
        "files": [],
        "source_files": [],
        "derived_files": [],
        "md5": {},
        "file_sizes": {},
        "size": 0,
        "status": "verified",
    }


def add_file(record: dict[str, Any], asset_root: Path, path: Path, source_rel: str,
             source_size: int, source_md5: str, status: str) -> None:
    root_rel = path.relative_to(asset_root).as_posix()
    asset_rel = source_rel.replace("\\", "/")
    record["files"].append(root_rel)
    record["source_files"].append(root_rel)
    record["md5"][asset_rel] = source_md5.lower()
    record["file_sizes"][root_rel] = int(path.stat().st_size)
    record["size"] += int(source_size)
    if status == "downloaded":
        record["status"] = "downloaded"


def get_hdri(entry: dict[str, Any], out: Path, metadata: dict[str, Any]) -> dict[str, Any]:
    record = base_record("hdri", entry, metadata)
    res = entry.get("res", "2k")
    files = get_json(f"/files/{entry['id']}")
    asset_root = out / "hdri" / entry["id"]
    try:
        source_file = files["hdri"][res]["hdr"]
    except KeyError as exc:
        raise ValueError(f"HDRI {entry['id']} has no {res} HDR file") from exc
    filename = f"{entry['id']}_{res}.hdr"
    dest = asset_root / filename
    status = fetch(source_file["url"], dest, source_file.get("md5", ""))
    add_file(record, out, dest, filename, source_file["size"], source_file["md5"], status)
    return record


def get_texture(entry: dict[str, Any], out: Path, metadata: dict[str, Any]) -> dict[str, Any]:
    record = base_record("textures", entry, metadata)
    res = entry.get("res", "2k")
    files = get_json(f"/files/{entry['id']}")
    asset_root = out / "textures" / entry["id"]
    record["maps"] = {}
    statuses = []
    for short, api_name in TEX_MAPS.items():
        source_file = files.get(api_name, {}).get(res, {}).get("jpg")
        if not source_file:
            continue
        filename = f"{short}.jpg"
        dest = asset_root / filename
        status = fetch(source_file["url"], dest, source_file.get("md5", ""))
        add_file(record, out, dest, filename, source_file["size"], source_file["md5"], status)
        record["maps"][short] = filename
        statuses.append(status)
    if not record["files"]:
        raise ValueError(f"texture {entry['id']}: no supported JPG maps at {res}")
    return record


def get_model(entry: dict[str, Any], out: Path, metadata: dict[str, Any]) -> dict[str, Any]:
    record = base_record("models", entry, metadata)
    res = entry.get("res", "2k")
    files = get_json(f"/files/{entry['id']}")
    asset_root = out / "models" / entry["id"]
    try:
        gltf = files["gltf"][res]["gltf"]
    except KeyError as exc:
        raise ValueError(f"model {entry['id']} has no glTF at {res}") from exc

    filename = f"{entry['id']}_{res}.gltf"
    dest = asset_root / filename
    status = fetch(gltf["url"], dest, gltf.get("md5", ""))
    add_file(record, out, dest, filename, gltf["size"], gltf["md5"], status)

    for source_rel, source_file in (gltf.get("include") or {}).items():
        rel_path = safe_relative_path(source_rel)
        included_dest = asset_root / rel_path
        status = fetch(source_file["url"], included_dest, source_file.get("md5", ""))
        add_file(
            record, out, included_dest, rel_path.as_posix(),
            source_file["size"], source_file["md5"], status,
        )
    return record


def load_existing(path: Path) -> dict[tuple[str, str], dict[str, Any]]:
    if not path.is_file():
        return {}
    with path.open("r", encoding="utf-8") as handle:
        records = json.load(handle)
    if not isinstance(records, list):
        raise ValueError(f"existing manifest must be a JSON array: {path}")
    return {
        (str(record.get("type", "")), str(record.get("id", ""))): record
        for record in records
        if record.get("type") and record.get("id")
    }


def write_merged_manifest(path: Path, catalog: list[dict[str, Any]],
                          records: dict[tuple[str, str], dict[str, Any]]) -> None:
    ordered: list[dict[str, Any]] = []
    known: set[tuple[str, str]] = set()
    for entry in catalog:
        key = (entry["type"], entry["id"])
        if key in records:
            ordered.append(records[key])
            known.add(key)
    # Preserve non-Poly-Haven records such as bundled fonts and project-local assets.
    for key, record in records.items():
        if key not in known:
            ordered.append(record)
    tmp = path.with_name(path.name + ".part")
    with tmp.open("w", encoding="utf-8") as handle:
        json.dump(ordered, handle, indent=2, ensure_ascii=False)
        handle.write("\n")
    os.replace(tmp, path)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="assets")
    parser.add_argument(
        "--manifest",
        default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "manifest.json"),
    )
    parser.add_argument("--only", default="", help="comma list: hdri,textures,models")
    parser.add_argument("--metadata-only", action="store_true",
                        help="refresh source metadata and file manifests while verifying local files")
    args = parser.parse_args()

    manifest_path = Path(args.manifest)
    with manifest_path.open("r", encoding="utf-8") as handle:
        catalog = json.load(handle)
    if not isinstance(catalog, list):
        parser.error("catalog manifest must be a JSON array")

    selected_types = {value.strip() for value in args.only.split(",") if value.strip()}
    supported = {"hdri", "textures", "models"}
    unknown = selected_types - supported
    if unknown:
        parser.error(f"unsupported asset types: {sorted(unknown)}")

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    existing = load_existing(out / "manifest.json")
    records = dict(existing)
    selected = [entry for entry in catalog if not selected_types or entry["type"] in selected_types]
    failures: list[str] = []

    getters = {"hdri": get_hdri, "textures": get_texture, "models": get_model}
    for index, entry in enumerate(selected, start=1):
        key = (entry["type"], entry["id"])
        try:
            metadata = source_metadata(entry["id"])
            record = getters[entry["type"]](entry, out, metadata)
            previous = existing.get(key, {})
            # Preserve derived outputs and local provenance fields until the sync step refreshes hashes.
            if previous.get("derived_files"):
                record["derived_files"] = list(previous["derived_files"])
                for rel in previous["derived_files"]:
                    if rel not in record["files"] and (out / rel).is_file():
                        record["files"].append(rel)
            record["status"] = record.get("status", "verified")
            records[key] = record
            print(
                f"[{index}/{len(selected)}] {entry['type']:9s} {entry['id']:28s} "
                f"{record['size']/1e6:7.1f}MB {record['status']}",
                flush=True,
            )
        except Exception as exc:
            failures.append(entry["id"])
            print(
                f"[{index}/{len(selected)}] {entry['type']:9s} {entry['id']:28s} FAIL {exc}",
                flush=True,
            )
            records[key] = {"schema_version": "2.0", "type": entry["type"],
                            "id": entry["id"], "error": str(exc), "status": "error"}
        write_merged_manifest(out / "manifest.json", catalog, records)
        time.sleep(1.0)

    selected_success = sum(
        1 for entry in selected
        if not records.get((entry["type"], entry["id"]), {}).get("error")
    )
    print(
        f"DONE {selected_success}/{len(selected)} selected assets; "
        f"{len(records)} manifest records preserved at {out / 'manifest.json'}"
    )
    if failures:
        print("FAILED:", ", ".join(failures), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
