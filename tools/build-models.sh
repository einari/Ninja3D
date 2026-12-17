#!/usr/bin/env bash
# Rebuild the characters, sets and logos with Blender (headless) into assets/.
#   tools/build-models.sh [characters|sets|logos|all] [ids...] [--reuse-mesh] [--showcase]
set -euo pipefail
cd "$(dirname "$0")/.."
BLENDER=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}
what=${1:-all}; shift || true
run() { nice -n 10 "$BLENDER" --background --factory-startup --python "$@" 2>&1 | grep -E "Error|Traceback|File \"|^\[" || true; }
if [ "$what" = characters ] || [ "$what" = all ]; then run blender/build.py -- "$@"; fi
if [ "$what" = sets ] || [ "$what" = all ]; then run blender/build_set.py -- "$@"; fi
if [ "$what" = logos ] || [ "$what" = all ]; then run blender/build_logo.py -- "$@"; fi
