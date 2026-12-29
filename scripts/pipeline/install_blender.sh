#!/usr/bin/env bash
# Reproducible Blender installer. Update version, URL, SHA-256 and size together.
set -euo pipefail
VERSION="${1:-4.5.18}"
CACHE_DIR="${BLENDER_CACHE_DIR:-$HOME/.cache/blender-$VERSION-linux-x64}"
ARCHIVE="blender-$VERSION-linux-x64.tar.xz"
case "$VERSION" in
  4.5.18)
    URL="https://download.blender.org/release/Blender4.5/$ARCHIVE"
    SHA256="1109ac2261edee8d1074283ddefc6f150a7590e1d6c73ac00144ce64cc81ffad"
    BYTES="377791068"
    ;;
  *)
    echo "Unsupported Blender version '$VERSION'. Add a verified URL, SHA-256 and archive size first." >&2
    exit 2
    ;;
esac
if [[ ! -x "$CACHE_DIR/blender" ]]; then
  mkdir -p "$(dirname "$CACHE_DIR")"
  TMP_DIR="$(mktemp -d)"
  trap 'rm -rf "$TMP_DIR"' EXIT
  curl --fail --location --retry 4 --retry-delay 5 --output "$TMP_DIR/$ARCHIVE" "$URL"
  echo "$SHA256  $TMP_DIR/$ARCHIVE" | sha256sum --check -
  ACTUAL_BYTES="$(stat -c '%s' "$TMP_DIR/$ARCHIVE")"
  [[ "$ACTUAL_BYTES" == "$BYTES" ]] || { echo "Archive size mismatch: $ACTUAL_BYTES != $BYTES" >&2; exit 1; }
  tar -xJf "$TMP_DIR/$ARCHIVE" -C "$(dirname "$CACHE_DIR")"
  [[ -x "$CACHE_DIR/blender" ]] || { echo "Blender binary missing after extraction" >&2; exit 1; }
fi
"$CACHE_DIR/blender" --version | head -n 1
echo "BLENDER_PATH=$CACHE_DIR/blender"
