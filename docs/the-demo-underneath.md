# The demo underneath

## Where it comes from

`apps/web/src/demo/` is the 2D port of *Ninja 2* (`demoports/Ninja_2_by_Melon_and_Scoop`, commit
`26f981a`) turned into TypeScript. That port has its own long story in its README: the source that came
with the demo was not the source that shipped, so its scene code was taken from the disassembly of
`NINJA2.EXE`, and its timing from a capture of the real thing. Twelve scene routines, the animation player
and `main` are generators that yield at every vertical retrace. A runner drives them from the music's
clock; seeking replays the whole demo from zero, which takes about a second.

The 3D remake changes nothing in how the demo behaves. It adds types, and it adds one thing: a list of
what is drawn.

## The machine

`machine.ts` is the PC as the scenes see it: a 320×256 work buffer, the front buffer the monitor shows,
the 256-colour DAC, four buffers for layers, and the state of the timer interrupt:

| Counter | What | 3D uses it for |
|---|---|---|
| `aFrame`, `aSub`, `aTicksPer`, `aWrap`, `aCount`, `aTotal` | the current animation: picture, ticks into it, loop length, total | how far a clip is (`animShare`, `runShare`) |
| `ramps[0..2]` | three values that climb per tick until a limit: scroll positions | camera trucks and cranes |
| `clock` | the scene clock | effects keyed to the scene's time |
| `gTick` | ticks since the music started | everything else |

One tick is 1/57.1 s. The VGA registers say 57.64 Hz; the capture of the original runs 1% under that, and
the capture wins.

## The display list

Every drawing routine of the demo (`gfx.ts`) still draws its pixels. It now also *notes* what it drew:

```ts
export interface Draw {
  op: 'copy' | 'layer' | 'fog' | 'sprite' | 'zoom' | 'blur';
  pic: number;      // index into the 356 pictures of NINJA2.000, -1 if unknown
  bank: number;     // the colour bank it was unpacked to: 0, 64, 128, 192
  x: number; y: number; w: number;   // scroll position or screen position
  zoom?: { sx: number; sy: number; w: number; h: number; ox: number; oy: number };
}
```

The routines draw from buffers, not from pictures, so the machine keeps a table of which picture each
buffer holds: `DepackILBM` writes it, `note` reads it. When `ShowScreen` puts the work buffer on the
monitor, the notes so far become a `Frame`: the draws, the four banks with the picture and fade of each,
the scene's name and how many ticks it has run. `m.onShow` hears every frame; `m.shown` is the one on the
monitor now.

Two places in the demo draw raw pixels that came from the screen itself, not from a picture: the city's
last frame is copied into a layer and the chase is drawn over it; the logo averages each frame with the
last. For the first the machine `keep`s the draws that made the copied screen and `recall`s them when the
copy is drawn again, so the chase frame still says "city layers, then the kid".

## Scene names

The routines have no names in the executable. The port named them; the 3D remake gives each part of the
story a short name that the shots are keyed on. `m.scene` is set in `demo.ts` just before each part:

| Starts | Scene | Pictures | Shot |
|---|---|---|---|
| −17.2 s | `melon`, `2035` | gMELONSCOOP, g2035 | title cards ([logos](logos.md)) |
| −0.7 | `intro` | gSEQ1_LAYER1..3, aSEQ1_NINJA | the wasteland |
| 27.9 | `logo` | gSEQ2_LOGO, aSEQ2_LOGO | the NINJA logo flies away |
| 33.6 | `city`, `city-chase` | gSEQ3_*, aSEQ3_CHASE | the street, the crane down, the chase |
| 56.1 | `chase`, `caught`, `legs` | gSEQ4..6, aSEQ4..6 | the alley |
| 65.7 | `tower` | gSEQ7_*, aSEQ7_* | the tower |
| 77.4 | `surprise`, `turn` | aANGRY, aSEQ8 | the alley |
| 81.5 | `jump`, `air`, `landing` | gSEQ9, gSEQ11, aSEQ9..12 | the alley's end, the clouds |
| 102.2 | `faceoff` .. `flash`, `stand` | aSEQ13..19, gSEQ18, gSEQ20 | the fight |
| 118.7 | `laugh`, `cut`, `head`, `fog` | aSEQ21, gSEQ21, gSEQ22, aSEQ22 | the end |
| 143.6 | `Credits` | gCREDITS* | the credits |

`tools/raw/timeline.ts` runs the demo headless and writes the exact table, with every picture group each
scene draws, to `raw/timeline.json`.

## From counters to clips

`shots/progress.ts` turns the counters into shares:

- `animShare(m, frac)`: where the current loop is, 0 at its first picture, 1 at the end of its last,
  including the ticks the current picture has already been shown and the fraction of the next tick.
- `runShare(m, frac)`: the same over the whole animation (`aCount` of `aTotal`).
- `pictureOf(frame, first, count)`: which picture of a group the frame shows. Some scenes (the landing, the
  cut) don't use the interrupt's animation but count pictures themselves; the display list knows.

A shot poses an actor with `actor.pose(clip, share)`. Clips are baked in Blender at 60 fps; the share
picks the moment. So the drawn motion and the 3D motion begin, turn and end together, even where 1996
holds a picture for 7 ticks and the 3D clip moves through them smoothly.

## Between the ticks

The demo moves in ticks; the 3D picture is drawn at the browser's rate, 60 to 120 times a second. The
runner tells the director how far into the next tick the music is (`frac`), and every share includes it.
Motion that 1996 shows in steps of 1/57 s is smooth in 3D, and still lands on the same picture at the same
tick.
