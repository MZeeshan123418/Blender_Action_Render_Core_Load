#!/usr/bin/env python3
"""Resolve a live Poly Haven asset-file lock for safe public cache invalidation."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
import urllib.request
from pathlib import Path

API = "https://api.polyhaven.com"
UA = "Blender-Designer-Kit/2.0 (https://github.com/MZeeshan123418/Blender_Action_Render_Core_Load; public asset cache key)"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--github-output", default=os.environ.get("GITHUB_OUTPUT", ""))
    args = parser.parse_args()
    manifest_path = Path(args.manifest)
    catalog = json.loads(manifest_path.read_text(encoding="utf-8"))
    lock = {}
    for index, entry in enumerate(catalog, start=1):
        asset_id = entry["id"]
        url = f"{API}/info/{asset_id}"
        request = urllib.request.Request(url, headers={"User-Agent": UA})
        last_error = None
        for attempt in range(4):
            try:
                with urllib.request.urlopen(request, timeout=30) as response:
                    info = json.load(response)
                file_hash = info.get("files_hash")
                if not file_hash:
                    raise RuntimeError(f"Poly Haven returned no files_hash for {asset_id}")
                lock[asset_id] = file_hash
                print(f"[{index}/{len(catalog)}] locked {asset_id}", file=sys.stderr, flush=True)
                break
            except Exception as exc:
                last_error = exc
                if attempt < 3:
                    time.sleep(2 * (attempt + 1))
        else:
            raise RuntimeError(f"Could not resolve live file hash for {asset_id}: {last_error}")
        time.sleep(0.15)

    catalog_sha = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
    lock_bytes = json.dumps(lock, sort_keys=True, separators=(",", ":")).encode("utf-8")
    digest = hashlib.sha256(catalog_sha.encode("ascii") + b"\0" + lock_bytes).hexdigest()
    print(digest)
    if args.github_output:
        with open(args.github_output, "a", encoding="utf-8") as handle:
            handle.write(f"remote_lock={digest}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
