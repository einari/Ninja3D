#!/usr/bin/env python3
"""Run Python in the Blender that is open on this machine, through the socket of the "MCP for Blender" add-on
(127.0.0.1:9876): look at a character while it is posed, try a change, take a picture of the viewport, without
a headless rebuild.

    tools/blender/live.py 'print(len(bpy.data.objects))'      # code as an argument
    tools/blender/live.py -f some_script.py                    # or a file
    tools/blender/live.py --info                               # the scene
    tools/blender/live.py --shot /tmp/view.png [max_size]      # the 3D viewport as a picture

What the code prints comes back. The build scripts in blender/ stay the source of the assets: what is found
here is written back into them.
"""
import json
import socket
import sys


def call(kind, **params):
    s = socket.create_connection(('127.0.0.1', 9876), timeout=5)
    s.sendall(json.dumps({'type': kind, 'params': params}).encode())
    s.settimeout(180)
    buf = b''
    while True:
        part = s.recv(65536)
        if not part:
            break
        buf += part
        try:
            return json.loads(buf.decode())
        except ValueError:
            continue
    return json.loads(buf.decode())


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a or a[0] == '--info':
        out = call('get_scene_info')
    elif a[0] == '--shot':
        out = call('get_viewport_screenshot', filepath=a[1], max_size=int(a[2]) if len(a) > 2 else 1200, format='png')
    else:
        code = open(a[1]).read() if a[0] == '-f' else a[0]
        out = call('execute_code', code=code)
    r = out.get('result', out)
    print(r.get('result', r) if isinstance(r, dict) and 'result' in r else json.dumps(r, indent=1)[:4000])
    sys.exit(0 if out.get('status') == 'success' else 1)
