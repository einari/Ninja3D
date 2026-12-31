# Checking

Three tools, used after every change: the comparison sheet, the preview sheets, and the tests.

## 1996 beside 3D

The scrubber (`/scrub/`) is the same check as a tool: drag through the whole demo with both pictures on one timeline.

![The scrubber at 1:18.30, side by side](images/scrubber.jpg)

```sh
yarn dev                                   # in one terminal
node tools/compare/compare.ts              # docs/images/compare.png (kept in the docs as compare.jpg), 23 moments of the story
node tools/compare/compare.ts /tmp/x.png 95 101 105     # only these seconds
```

For each moment the left half is the monitor of 1996: the demo run headless to that second in node, its
front buffer through its palette. No capture, no browser: it is exactly what the demo draws. The right half
is the 3D app in headless Chrome, opened at `#t=<s>&freeze` and screenshot after it has settled.

![The comparison sheet](images/compare.jpg)

`compare.ts` also takes scene names: `compare.ts /tmp/x.png chase:8 cut:6` spreads 8 and 6 moments evenly
through those scenes, for frame-by-frame checks. `OVERLAY=1` lays the 1996 frame over the 3D one at half
strength, to line up cameras. More switches:

- `BLUR=1`: the still is drawn in motion (`#moving`: alternately 1/60 s before the moment and at it), so the
  motion blur shows as it does while playing. For the sprints (chase, city-chase), the air and the slash.
- `HASH='cam=px,py,pz,tx,ty,tz,fov'`: hold the camera there whatever the shot says (fitting a camera by hand;
  the shot's own numbers come after).
- `W=640`: bigger pictures.

`node tools/compare/frames.ts out.png chase:12` is the 1996 half alone, with each frame's display list
(which pictures are drawn where) printed: the sprites' bounding boxes give the people's places, to put down
from a fitted camera.

Look for: is it the same scene; is the same person in the picture, the same size, at the same place; does
he do the same thing; is the light from the same side; is it as dark. In the app the key C shows the same
pair live.

## Does one scene colour the next? `tools/compare/leaks.ts`

`node tools/compare/leaks.ts <folder>` takes 28 moments twice, opened straight and arrived at from another scene, and
prints the mean difference: about 0 to 1 is grain. More means that a shot leaves something set (`Stage.look` resets it).

## Preview sheets

```sh
tools/preview/preview.sh ninja views       # four sides and the head, workbench, one sheet
tools/preview/preview.sh ninja anims       # every clip at six moments, eight clips a sheet
tools/build-models.sh sets alley --preview # every camera mark of the set
```

The character sheets are compared with the contact sheets of 1996 in `assets/sheets/`; the set renders with
the paintings in `raw/pictures/` (see the alley's picture in [sets](sets.md)).

`node tools/shot/shot.ts '<url>' /tmp/out 'wait:2000,shot:a,eval:<js>'` opens the app in headless
Chrome, takes screenshots and evaluates expressions; `window.ninja3d` exposes the machine (`m`), the stage
and the clock. That is how the black title card was explained: `eval:` of the stage's brightness said 0
while the logo was there, lit, in front of the camera.

## Tests

```sh
yarn test
```

`apps/web/test/demo.test.ts` runs the demo to the credits in node (about a second) and checks the bridge:

- the credits start 143.6 s after the first note (the port's timing has not moved);
- every scene the demo shows has a shot;
- every frame of the story draws a picture the display list knows;
- every clip a shot poses exists in the character's JSON;
- every mark a shot asks for exists in the set's JSON.

The last two catch the commonest mistake of all: renaming a clip or a mark in Blender and not in the shots.

Two more files belong to the game and the clock:

- `course.test.ts`: the chase's generated courses always have a way through (60 seeds, three difficulties), the
  first stretch is clear, and there are discs and gifts;
- `music.test.ts`: the story's clock (`StoryClock`) never hangs or leaps whatever the music does: a tune that ends
  early, one that stalls, a page that stood still.

## Frame time

```sh
node tools/shot/fps.ts 15            # frame times at 15 s, playing, on this machine's GPU (1280x720)
node tools/shot/fps.ts 15 1920 1080
```

Prints the median and 95th percentile of 240 frames and the triangles drawn. The intro (the heaviest set)
measured on an M-series Mac at 1280x720: 16.6 ms median, 18 ms p95 (vsync-bound), about 380,000
triangles in the picture. The storm clouds are decimated hard (they are 1.3 to 2.9 km away) and nothing in
the sky casts shadows: before that the intro drew 1.4 million triangles a frame and its set was 14 MB.

## Clip by clip (CORE 3D's check)

```sh
S=2 node tools/compare/clips.ts /tmp/clips.png land caught legs      # names from tools/compare/clips.json
```

For each animation of 1996 in `tools/compare/clips.json` (its scene, first picture, count, and the pictures
to show), the running demo is searched for the moment each picture is first on screen and where. Top row:
the 1996 monitor at those moments, cropped to the box every picture of the sprite covers; bottom row: the 3D
picture at the same moments, the same crop. Pose, body, timing and place read off column by column, as CORE
3D compares its clips to the sprite sheets of DiMaga.

## The pictures of 1996, playing

The viewer plays the pictures a clip is modelled on, ten a second, beside the clip. The strips are made by
`uv run -q --with pillow python tools/raw/strips.py` into `assets/strips/` (one grid per group and
`index.json`).

## The frame-by-frame book

`docs/frames/README.md`: the whole demo at five frames a second, 1996 beside the remake, a sheet for every two
seconds. Made by `node tools/compare/book.ts` (all, or `book.ts 83 93` for seconds, or `book.ts air landing`
for scenes). It takes about 25 minutes for everything; to keep working meanwhile, freeze the app first with
`tools/compare/snapshot.sh` (a build served on port 5191) and run `URL=http://localhost:5191/ node
tools/compare/book.ts`. Look through the sheets of a scene, write what is off into `docs/todo.md` under
"Log of the sweep", fix, make that scene's sheets again.

## Settled by the user: not to be changed by a sweep

The intro's sky is the marched storm clouds and the zooming logo is lit and glossy at its first size. Both were
"corrected" towards the 1996 pictures in round 4 and looked worse; both were put back. See the top of `docs/todo.md`.

## By numbers: `tools/compare/boxes.ts`

`node tools/compare/boxes.ts <scene> <ninja|kid|mutant> [group]` (FPS env, default 10): the 1996 sprite's box
on the screen against our figure's projected joints, per moment, with the offsets. Use it before and after
moving a figure or a camera; it found the mutant 40 px off in the chase and the kid's leaps 20 rows low, which
the 5 fps sheets had not shown. The box includes sword and cloth; two figures in one sprite need colour boxes.
