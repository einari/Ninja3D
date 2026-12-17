#!/usr/bin/env bash
# Build a character with workbench previews and compose them into contact sheets.
#   tools/preview/preview.sh <id> [views|anims] [--only=a,b]
# Needs uv (for Pillow). Output goes to $NINJA3D_PREVIEW (default /tmp/ninja3d_preview).
set -euo pipefail
cd "$(dirname "$0")/../.."
BLENDER=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}
id=$1; mode=${2:-views}; shift; [ $# -gt 0 ] && shift
out=${NINJA3D_PREVIEW:-/tmp/ninja3d_preview}
stamp=$(date +%s)
rm -rf "$out/$id"
PY="uv run -q --with pillow python"
if [ "$mode" = views ]; then
  nice -n 10 "$BLENDER" --background --factory-startup --python blender/build.py -- "$id" --no-anims --no-export --preview "$@" 2>&1 | grep -E "Error|Traceback|File \"|^\[" || true
  $PY tools/preview/views.py "$out/$id" "$out/${id}_views_$stamp.png"
else
  nice -n 10 "$BLENDER" --background --factory-startup --python blender/build.py -- "$id" --no-export --anim-preview "$@" 2>&1 | grep -E "Error|Traceback|File \"|^\[" || true
  $PY tools/preview/sheets.py "$out/$id/anims" "$out/${id}_anims" 8
fi
