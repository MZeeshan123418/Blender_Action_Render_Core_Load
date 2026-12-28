#!/bin/bash
# Build every shot (.blend + QA stills). Usage: scripts/build_all.sh [OUTDIR] [SHOTS...]
# Runs each shot in its own Blender process; logs to OUTDIR/logs/<shot>.log; prints OK/FAIL summary.
set -u
HERE=$(cd "$(dirname "$0")" && pwd)
ROOT=$(dirname "$HERE")
OUT=${1:-$ROOT/build}
shift || true
SHOTS="$@"
[ -z "$SHOTS" ] && SHOTS=$(cd "$ROOT" && python3 -c "from film import timeline; print(' '.join(s[0] for s in timeline.SHOTS))")
B=${BLENDER:-/var/cache/zai-blender/blender-4.5.18-linux-x64/blender}
mkdir -p "$OUT/logs" "$OUT/qa" "$OUT/shots"
xrun() { PATH=/tmp/bin:$PATH xvfb-run -a -s "-screen 0 1280x540x24 -noreset +extension GLX +render -ac" "$@"; }
ok=(); fail=()
for s in $SHOTS; do
  t0=$(date +%s)
  if xrun "$B" --background --factory-startup --python-exit-code 1 --python "$HERE/build_shot.py" -- "$s" --qa 3 --res 640 --spp 2 --out "$OUT" > "$OUT/logs/$s.log" 2>&1; then
    ok+=("$s:$(($(date +%s)-t0))s")
  else
    fail+=("$s:$(($(date +%s)-t0))s")
  fi
done
echo "OK: ${ok[*]}"
echo "FAIL: ${fail[*]}"
for f in "${fail[@]}"; do s=${f%%:*}; [ -n "$s" ] && { echo "--- $s"; grep -E "Error|Traceback|line [0-9]+|File \"" "$OUT/logs/$s.log" | tail -8; }; done
