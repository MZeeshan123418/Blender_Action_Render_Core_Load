#!/usr/bin/env python3
"""Fail-closed public repository boundary and high-confidence secret scan.

Scans Git-tracked files only. Public binaries must be explicitly allowlisted,
content-pinned and accompanied by license records. This is not a replacement
for full-history secret scanning or GitHub secret-scanning controls.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path

SECRET_PATTERNS = (
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{30,}\b"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{20,}\b"),
    re.compile(r"\bAIza[0-9A-Za-z_\-]{30,}\b"),
    re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]{30,}"),
)
SENSITIVE_PATH = re.compile(
    r"(^|/)(?:\.env(?:\..*)?|secrets?|credentials?)(/|$)|"
    r"\.(?:pem|key|p12|pfx|rdp|kdbx|ppk)$|"
    r"(^|/)id_(?:rsa|ed25519)$",
    re.IGNORECASE,
)
MAX_TEXT_BYTES = 4 * 1024 * 1024


def check_paths(paths: list[str], allowlisted_assets: set[str],
                support_files: set[str]) -> list[str]:
    errors = []
    allowed_under_assets = allowlisted_assets | support_files
    for path in paths:
        normalized = path.replace("\\", "/")
        if SENSITIVE_PATH.search(normalized):
            errors.append(f"credential/private path pattern: {normalized}")
        if normalized.startswith("assets/") and normalized not in allowed_under_assets:
            errors.append(f"unapproved tracked asset path: {normalized}")
    return errors


def scan_text(path: str, text: str) -> list[str]:
    findings = []
    for pattern in SECRET_PATTERNS:
        if pattern.search(text):
            findings.append(f"{path}: possible credential matching {pattern.pattern}")
    return findings


def validate_repository(root: Path) -> list[str]:
    root = root.resolve()
    errors = []
    manifest_path = root / "security/public_assets.json"
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"cannot load public asset allowlist: {exc}"]

    assets = manifest.get("assets", [])
    allowlisted = {item["path"]: item for item in assets}
    support_entries = manifest.get("support_files", {})
    if not isinstance(support_entries, dict):
        return ["public support_files must map each license/notice path to a Git blob SHA-1"]
    support = set(support_entries)
    try:
        result = subprocess.run(
            ["git", "ls-files", "-z"], cwd=root, check=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        tracked = [value.decode("utf-8", "strict") for value in result.stdout.split(b"\0") if value]
    except (OSError, subprocess.CalledProcessError, UnicodeDecodeError) as exc:
        return [f"cannot enumerate Git-tracked files: {exc}"]

    errors.extend(check_paths(tracked, set(allowlisted), support))
    tracked_set = set(tracked)

    for path, expected_blob in support_entries.items():
        if path not in tracked_set:
            errors.append(f"required public license/notice file is missing: {path}")
            continue
        try:
            actual_blob = subprocess.check_output(["git", "hash-object", "--", path], cwd=root, text=True).strip()
        except (OSError, subprocess.CalledProcessError) as exc:
            errors.append(f"{path}: cannot calculate Git blob hash: {exc}")
            continue
        if actual_blob != expected_blob:
            errors.append(f"{path}: rights/notice content differs from the reviewed public allowlist")

    for path, expected_blob in support_entries.items():
        if path not in tracked_set:
            errors.append(f"required public license/notice file is missing: {path}")
            continue
        try:
            actual_blob = subprocess.check_output(["git", "hash-object", "--", path], cwd=root, text=True).strip()
        except (OSError, subprocess.CalledProcessError) as exc:
            errors.append(f"{path}: cannot calculate Git blob hash: {exc}")
            continue
        if actual_blob != expected_blob:
            errors.append(f"{path}: rights/notice content differs from the reviewed public allowlist")

    for path, item in allowlisted.items():
        if path not in tracked_set:
            errors.append(f"allowlisted public asset is missing from Git: {path}")
            continue
        license_file = item.get("license_file")
        if not isinstance(license_file, str) or license_file not in tracked_set:
            errors.append(f"{path}: required license file is not tracked")
        try:
            blob = subprocess.check_output(
                ["git", "hash-object", "--", path], cwd=root, text=True
            ).strip()
        except (OSError, subprocess.CalledProcessError) as exc:
            errors.append(f"{path}: cannot calculate Git blob hash: {exc}")
            continue
        if blob != item.get("git_blob_sha1"):
            errors.append(f"{path}: content hash differs from reviewed public allowlist")

    for path in tracked:
        file_path = root / path
        try:
            payload = file_path.read_bytes()
        except OSError as exc:
            errors.append(f"{path}: cannot read tracked file: {exc}")
            continue
        if path in allowlisted:
            continue
        if len(payload) > MAX_TEXT_BYTES:
            errors.append(f"{path}: unapproved large tracked file ({len(payload)} bytes)")
            continue
        if b"\0" in payload:
            errors.append(f"{path}: unapproved binary file is tracked")
            continue
        try:
            content = payload.decode("utf-8")
        except UnicodeDecodeError:
            errors.append(f"{path}: non-UTF8 tracked file is not in the public asset allowlist")
            continue
        errors.extend(scan_text(path, content))

    if not assets:
        errors.append("public asset allowlist must not be empty")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", default=".")
    args = parser.parse_args()
    errors = validate_repository(Path(args.repo_root))
    if errors:
        for error in errors:
            print(f"PUBLIC BOUNDARY ERROR: {error}")
        return 2
    print("PUBLIC BOUNDARY OK: tracked files, binary allowlist, font hashes and text secret scan")
    print("NOTE: scan covers the current tracked tree, not complete Git history.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
