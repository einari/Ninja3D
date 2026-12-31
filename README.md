# NINJA 3D

*Ninja 2* by Melon Dezign and SCOOP (MS-DOS, 1996), remade in real-time 3D for the web.

The demo of 1996 still runs: its graphics file, its scene code and its timer, ported to TypeScript, play
the whole story unseen, frame for frame, against the original music. Nothing of it is shown. What it
*draws* becomes a list: which picture, where, how. A director reads that list every frame and makes the
same moment in 3D: a set built in Blender, three characters sculpted, painted, rigged and animated in
Blender after the pictures of 1996, a camera that frames them the way the pictures did. The 3D picture
cannot drift from the original, because the original decides every frame.

![The 1996 picture (left of each pair) and the 3D one (right), at the same moments](docs/images/compare.jpg)

*Left of each pair the monitor of 1996, rendered headless from the demo itself; right the 3D app frozen
at the same moment. `node tools/compare/compare.ts` makes this sheet.*

**Play it in the browser: https://einari.github.io/Ninja3D/** (the demo, the game, the viewer and the scrubber, and
these pages as a [website](https://einari.github.io/Ninja3D/docs/)). It is rebuilt and published from `main` on every change
([how](docs/publishing.md)).

| | |
|---|---|
| ![The demo: the wasteland at the end of the alley](docs/images/demo-alley.jpg) | ![The demo: the mutant's head, 1:18 in](docs/images/demo-head.jpg) |
| ![The start screen](docs/images/start.jpg) | ![The scrubber: 1996 and 3D side by side](docs/images/scrubber.jpg) |

## Watch it

```sh
yarn install
yarn dev                  # http://localhost:5190/
```

| Key | |
|---|---|
| click, Enter | start (the browser wants a gesture for the music) |
| F | full screen |
| ← → | seek 5 s back or forward |
| Space | pause, resume |
| C | the picture of 1996 beside the 3D one |

URL options after `#`: `t=42` starts 42 s after the first note, `freeze` stops there (for pictures),
`hud` shows the clock and the scene, `compare` opens with the 1996 picture beside, `low` turns off the
expensive effects. Example: `http://localhost:5190/#t=95&hud&compare`.

The scrubber is at `/scrub/` (one click from the start screen): the whole demo with the 1996 picture and the 3D one
side by side, one above the other, overlaid or wiped (keys 1-4), on one timeline from the first frame to the end of
the credits. Drag the track to scrub; space plays (with the music at speed 1, S), ← → step a second (shift: five),
`,` `.` one tick, `[` `]` jump scene by scene. Scenes with the mutant in them are marked under the track; the URL
follows the playhead (`/scrub/#t=78.3`).

![The game's start screen: choose a fighter and a level](docs/images/game-menu.jpg)

**The game** is at `/game/` (and one click from the start screen): third person, as the Ninja, the Mutant, Sean of CORE 3D or one of DiMaga's own team,
free to go anywhere in four levels, against both casts; and a chase over three lanes, for the Kid too, with somebody behind. [How it is made](docs/the-game.md).

![The Ninja in Year 2035, the first level](docs/images/game-play.jpg)

The viewer is at `/viewer/` (and one click from the start screen): turn the characters, play every clip, see
the pictures of 1996 each clip was made after, and stand them in any of the places, seen from the cameras of
its paintings or flown round freely (`/viewer/?place=alley#mutant`).

![The viewer: the mutant and the list of his clips](docs/images/viewer.jpg)

`tools/blender/roto.py ninja out.png 98 100.5` lays the character, posed by its clip and rendered by the open
Blender through the shot's camera, over the frames of 1996 of those moments
([animation](docs/animation.md#posing-over-the-pictures-rotomation)).

`tools/blender/live.py` runs Python in the Blender that is open on the machine, through the socket of the
"MCP for Blender" add-on (port 9876): open a built character, pose it, look at the viewport
(`--shot file.png`), try a change. What is found goes back into `blender/`, which stays the source.

## How it was made

The full write-up is in [docs/](docs/README.md). In short:

- [From 2D to 3D](docs/2d-to-3d.md): the idea, what was kept, what was measured, what was built anew.
- [The demo underneath](docs/the-demo-underneath.md): the port of 1996 and the display list the 3D reads.
- [The original data](docs/original-data.md): `NINJA2.000`, 356 pictures, and what `raw/` holds.
- [The look](docs/the-look.md), [characters](docs/characters.md), [animation](docs/animation.md), [sets](docs/sets.md), [logos](docs/logos.md):
  everything built with Blender, by scripts, from the pictures.
- [Shots](docs/shots.md): the director, cameras, light, fades and effects.
- [The game](docs/the-game.md): third person, four levels and a chase, both casts.
- [Checking](docs/checking.md) and [lessons learned](docs/lessons-learned.md).
- [Publishing](docs/publishing.md): the GitHub Pages build.

## Building the assets

Everything in `assets/` except `assets/original/` is built by scripts and checked in, so the app runs
without Blender. To rebuild, with Blender 5 (`$BLENDER`, default `/Applications/Blender.app`):

```sh
node tools/raw/dump.ts                       # pictures of 1996 -> raw/pictures, assets/sheets
node tools/raw/timeline.ts                   # the scene time table -> raw/timeline.json
tools/build-models.sh characters             # ninja, kid, mutant and the team -> assets/characters (about 1 min each)
tools/build-models.sh characters ninja --reuse-mesh   # only the animation, keep the sculpt
tools/build-models.sh sets                   # alley (and the tower scene in it), wasteland, street, sky -> assets/sets
uv run --with potracer --with pillow --with numpy python tools/trace/trace.py   # drawn lettering -> assets/vector
tools/build-models.sh logos                  # title cards, NINJA logo, credits as lettering -> assets/logos
tools/preview/preview.sh ninja views         # workbench pictures of a character, as a sheet
tools/preview/preview.sh ninja anims         # every clip, six moments each
```

**The characters' Blender files are the source**: `blender/characters/ninja.blend`, `kid.blend`,
`mutant.blend` hold the mesh, the rig and one action per clip. Sculpt, paint, pose and key in them, save, and
`tools/build-models.sh characters <id>` exports what is in the file. The scripts beside them are generators,
run only when asked: `--anims` writes the script's clips into the file again (a clip changed in Blender is
left alone), `--generate` makes the mesh again too. See [docs/characters.md](docs/characters.md).
Sets and logos still save their `.blend` in `blender/out/` to look at what a script made.

## Layout

```
assets/original/     NINJA2.000 (the graphics file of 1996) and the music, untouched
assets/characters/   GLB + JSON per character: mesh, skin, clips, and what each clip copies
assets/sets/         GLB + JSON per place: geometry, and named marks for people and cameras
assets/vector/       the drawn NINJA lettering traced into curves (SVG and JSON)
assets/logos/        the title cards, the logo and the credits as extruded lettering
assets/sheets/       one contact sheet per picture group of 1996 (used by the viewer and the docs)
raw/pictures/        all 356 pictures of NINJA2.000 as PNG, named after the demo's symbols
raw/timeline.json    every scene, its start and end against the music, and what it draws
blender/             the Blender scripts: core3d/ (the kit, from CORE 3D), characters/, sets/, build*.py
blender/characters/  the characters: <id>.blend (the source) and <id>.py (the generator it was first made by)
blender/out/         the .blend files of sets and logos, as their scripts made them
apps/web/src/demo/   the demo of 1996 in TypeScript, with the display list
apps/web/src/render/ the 3D side: stage, actors, sets, logos, pictures as textures, effects
apps/web/src/shots/  one shot per scene of 1996, the director that runs them
tools/               raw dump and timeline, preview sheets, screenshots, the comparison sheet, site/ (docs as web pages)
.github/workflows/   the build that publishes to GitHub Pages
assets/levels/       the game's levels (GLB + JSON)
assets/core3d/       the CORE 3D cast the game uses, from tools/sync-core.sh
docs/                how it was made
```

## Tests

CI (`.github/workflows/pages.yml`) runs the same on every push to `main` before it publishes.

```sh
yarn typecheck
yarn test       # runs the demo to the credits (every scene has a shot, every clip and mark it asks for exists),
                # the chase's courses always have a way through, the story's clock survives bad music
```

## Credits

*Ninja 2* by SCOOP & Melon, MS-DOS, 1996. From `NINJA2.NFO`:

| Role | Authors |
|---|---|
| Coding | Adept / SCOOP |
| Backgrounds & animations | Joachim Barrum & Michael Noguchi |
| Music | Jason / Melon |
| Timing | Adept & Jason |
| Protected mode extender | PMODE, by TRAN |
| Music player | MIDAS, by Petteri Kangaslampi and Jarno Paananen |

The graphics file and the music in `assets/original/` are theirs, used here to show their work in a new way.
Every person, place and logo in the 3D version is modelled after their pictures.

The port of the demo to the web this remake runs on top of is
[demoports/Ninja_2_by_Melon_and_Scoop](../demoports/Ninja_2_by_Melon_and_Scoop). The Blender kit
(`blender/core3d/`) and the method come from CORE 3D (`DiMaga/Core3D`).
