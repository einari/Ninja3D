#!/bin/bash
# Bring what the game (apps/web/game) uses of the other project, Core3D, into this one, so that this
# repository builds by itself: its people, sounds, music and the DiMaga logo, and the Blender modules of its places.
#
#   tools/sync-core.sh <path to Core3D>
#
# Nothing here is edited by hand; run it again after Core3D has changed.
set -euo pipefail
from="${1:?usage: tools/sync-core.sh <path to Core3D>}"
to="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p "$to/assets/core3d" "$to/blender/stages"
rsync -a --delete --include='*/' --include='*.glb' --include='*.json' --exclude='*' "$from/assets/characters/" "$to/assets/core3d/characters/"
mkdir -p "$to/assets/core3d/logos"
cp "$from/assets/logos/dimaga.glb" "$to/assets/core3d/logos/dimaga.glb"
rsync -a --delete "$from/assets/core/sound/" "$to/assets/core3d/sound/"
rsync -a --delete "$from/assets/core/music/" "$to/assets/core3d/music/"
python3 - "$from/assets/core/manifest.json" "$to/assets/core3d/manifest.json" <<'P'
import json, sys
m = json.load(open(sys.argv[1]))
json.dump({'sounds': m['sounds'], 'music': m['music']}, open(sys.argv[2], 'w'), indent=1)
P
for f in __init__ common kit street roof palace shrine; do
  [ -f "$from/blender/stages/$f.py" ] && cp "$from/blender/stages/$f.py" "$to/blender/stages/$f.py"
done
du -sh "$to/assets/core3d" "$to/blender/stages"
