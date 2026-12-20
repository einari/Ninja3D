#!/bin/sh
# A still copy of the app as it is now, served on its own port, so the frame-by-frame book (tools/compare/book.ts)
# can run for half an hour while the source is being changed: `tools/compare/snapshot.sh` then
# `URL=http://localhost:5191/ node tools/compare/book.ts`.
set -e
cd "$(dirname "$0")/../.."
nice -n 10 yarn build >/dev/null
rm -rf /tmp/n3d/snap && mkdir -p /tmp/n3d && cp -R apps/web/dist /tmp/n3d/snap
pkill -f "http.server 5191" 2>/dev/null || true
(cd /tmp/n3d/snap && nohup python3 -m http.server 5191 >/dev/null 2>&1 </dev/null &)
sleep 1
echo "http://localhost:5191/"
