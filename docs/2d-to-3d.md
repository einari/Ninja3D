# From 2D to 3D

## The idea

A demo is a film that is computed. *Ninja 2* computes its film from 356 pictures: backgrounds painted in
Deluxe Paint, animations drawn in Autodesk Animator, put on the screen by twelve scene routines in C and
assembly, timed by a timer interrupt against a tracker module. Its story lasts 143.6 seconds; the music
plays on for 48 more under the credits.

A 3D version could be made in two ways. One is to watch the demo and make a film like it: a new timeline,
new cuts, new timing, tuned by eye until it feels the same. The other is to keep the demo running and let
it decide. Ninja 3D does the second. The port of 1996 to the web (`demoports/Ninja_2_by_Melon_and_Scoop`)
already runs the original scene code, line by line, from the shipped executable's timing. Here it runs
again, with nothing shown. Every time it would put a frame on the monitor, it hands over a list of what
the frame is made of. The 3D side turns that list into a 3D picture.

So the 3D one has the original's cuts, the original's timing, down to a tick of 1/57.1 s, and its
original music, without a single number having been copied by hand. It is the same approach CORE 3D took
for a game: there the 2D game still runs with its slopes, hit boxes and sprite animations, and the 3D
characters are posed at the exact moment of the sprite they replace.

## Kept: the demo is still there

| Kept | How |
|---|---|
| The graphics file `NINJA2.000` and the music | in `assets/original/`, untouched, loaded at run time |
| The scene routines | `apps/web/src/demo/scenes/`, ported from the disassembly of `NINJA2.EXE` by the 2D port |
| The timer interrupt | `machine.ts`: one animation, three ramps, a scene clock, 57.1 ticks a second |
| The palette and its fades | `ILBM_Palette` still fades each bank of 64 colours; the 3D side reads the fade |
| The order and length of every scene | the generator `demo()` in `demo.ts`; seeking replays it from zero |

What the demo draws is never shown (except with the key C, beside the 3D picture, as a check). Its pixels
are still computed, because the scene code reads them back in two places (the logo's motion blur, the
city's last frame under the chase), and because the comparison needs them.

## Measured: one moment, two pictures

Nothing in the 3D side keeps its own time. A shot gets the frame the demo shows, the demo's counters and
the fraction of the next tick, and makes its picture from those alone. Seeking to any second gives the
same picture as playing up to it.

Where 3D and 2D must agree, they are measured against each other, not tuned:

- **Motion.** A clip is not played on a clock. It is posed at the *share* the pictures of 1996 have reached:
  picture 7 of 35, a third of the way through the tick, is 7.33/35 of the clip. `shots/progress.ts`.
- **Scrolling.** The intro scrolls three layers; the near one is the ground the ninja stands on. The 3D
  camera trucks by 0.0075 m per pixel of that layer, the ninja's sprite height (about 300 px) over his
  model's (2.09 m). The far layers' parallax comes from depth for free.
- **Zoom.** The logo's `BitmapZoom` shrinks from 7,600 to 54 pixels wide. The 3D logo flies away so that its
  width on screen is the zoomed width of 1996, frame by frame.
- **The tower.** The 800-row picture of the ninja scrolls from his shins to his head. The 3D camera's height
  is the row at the centre of the screen, mapped onto his 2.09 m.
- **Fades and flashes.** The palette fade of the colour banks a frame draws with becomes the brightness of
  the 3D picture: −64 black, 0 normal, above 0 towards white. Lightning, the flash after the slash, the
  fade-outs between scenes: all from the palette of 1996.

## Built anew: people

Three characters tell the story: the ninja, the kid, the mutant. Each is a Python module in `blender/characters/` that
sculpts the body as signed distance fields, paints it procedurally, retopologises it into a game mesh,
skins it to a humanoid rig and animates it. The kit is CORE 3D's (`blender/core3d/`, copied, not
rewritten). The game has more of them, built the same way (DiMaga's eleven monkeys and Jan) or brought in from CORE 3D
(Sean and the rest). [Characters](characters.md), [animation](animation.md), [the game](the-game.md).

![The cast: the ninja, the kid, the mutant, from four sides](images/cast.jpg)

What each must keep from his pictures is written at the top of his module, as in CORE 3D: what identifies
him at 80 pixels. For the ninja: the wedge of shoulders on stilts of legs; the red of scarf, tails and
sash; the sword's diagonal across the back; the pale wrapped hands.

## Built anew: places

The paintings of 1996 are seen from one camera each. In 3D a place has to work from every camera that
looks at it, so each place is built once and the cameras are put where the painters stood. Seven
paintings, from the chase to the walk into the fog, turn out to be one alley seen from seven places.
[Sets](sets.md).

![The alley in six scenes: 1996 left, 3D right](images/alley.jpg)

Everything is rebuilt, down to the storm clouds of the intro and the fog at the end. The first version
hung the paintings of 1996 behind the 3D world for skies, far cities and fog; it looked like a game in front
of a picture, and the comparison showed it in every frame. Now skies are gradient domes, clouds and fog are
metaballs painted by direction, the far cities are boxes in flat paint. The whole world is cel-shaded with
ink lines on the characters, as the drawings are. [The look](the-look.md).

## Built anew: logos

Text is set again in fonts that match it, and the hand-drawn NINJA logos are traced into Bezier outlines,
then extruded and bevelled in Blender. The credits are text too, so they are sharp at any resolution.
[Logos](logos.md).

## Compared: how to make such a pair

The test of the whole approach is a sheet like the one on the front page: the monitor of 1996 at a
moment, rendered headless from the demo, next to the 3D app frozen at the same moment. It is made by
`tools/compare/compare.ts` and it is how most mistakes in this project were found: a fight close-up that
showed the wrong person, a scene that was black because the wrong colour bank decided its brightness, a
mutant who fell over where in 1996 he stands cut in two. [Checking](checking.md).
