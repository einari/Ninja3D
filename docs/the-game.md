# The game

`/game/`: a third-person fighting game (the camera goes behind your fighter) with the people of this demo and of CORE 3D, apart from the demo and
beside it. You are the Ninja, Sean, the Mutant or one of the eleven **monkeys**, DiMaga's own team. Every level is open from the start: find the kid, beat the boss, or just
go about and fight. The gates lead from level to level. And there is **the chase**, where one only runs, for all of them and the Kid too (below).

![The start screen: the fighters, the levels, difficulty](images/game-menu.jpg)

The start screen has two floors (`hall.ts`): the four fighters below, the monkeys above, with the DiMaga sign of 1996 turning slowly in their middle. On each they
stand in a circle on a ground without an end, under one lamp whose cone of light goes over softly into the dark. The light on the people is white: the floor's colour is only in its ground and in the far side of the cone. Whoever is chosen, the camera goes round to him: left
and right on the row of names, LB and RB anywhere, a click beside him; the button under the names, LT or RT, Page Up or Page Down go to the other floor. The Kid does not fight: with him only the chase can be chosen.

| Key | Xbox | The Ninja | Sean |
|---|---|---|---|
| F or J | X | long sword, three strokes in a row | light blade, three quick strokes |
| R or K | LT | ward off; at the last moment the blow is turned back | throw the blade, hold to charge (no sword: ward off) |
| C or L (half the bar) | RT | cuts through everyone before him | a storm round him |
| Space | A | jumps twice; hold to climb | jumps high; hold to climb |
| G or H | LB | shoots up, opens his arms, tumbles, falls | - |
| X or U | Y | sword away / drawn | the same |
| E or O | B | pick up, put down; the kid; a gate | the same |
| Q or I | RB | dash | the same |

The **Mutant** has no sword and needs none: X hook, hook and both fists down; LB leaps at them and comes down hard; RT makes the ground jump round him (half the
yellow bar); LT wards off with both arms. He is slower, feels blows less, and throws farther. The kid does not wait to be saved by him: he roars, and the kid runs.
Where he would meet himself as the boss, the Ninja stands there.

The **monkeys** (`team.ts`: Eivind, Jack, Joachim, Mikael, Ole Petter, Kim, Stein, Einar, Sigurd, Roar, Chester) fight with bare hands and with what they have about them
(`toys.ts`): **Sigurd throws coffee mugs**, the programmers floppy disks, the other artists pencils, Jack mobile phones, Kim CDs. R, K or LT throws, held it draws back and
hits harder; C, L or RT (half the green bar) whirls round and throws fourteen of them; X punches. They do not fly and do not ward off. There is always another mug.

**Jan**, their boss, is one of the gang: three in each level, in the place of a Manolo (`JAN` in `game.ts`). He punches and throws his briefcase.

Without the sword the strike is a **punch** (left, right, one from below); with his hands full it is a **throw**. Picking up needs
the sword away. W A S D or the left stick walks, Shift or the stick pushed right out runs, M or View is the map, P, Esc or Menu
pauses. The buttons of the mouse do nothing. The menus work by controller and by arrow keys, and **Controls** (start menu and pause) draws the
controller with every button named (`controls.ts`). For tests: `/game/?play&who=sean&level=swamp` starts at once.

![The first level, Year 2035: the Ninja in the alley, minimap top right](images/game-play.jpg)

## The camera (`chase.ts`)

After Super Mario 64's (`camera.c` of the decompilation), where a cameraman flies after Mario:

- It trails him: run away and it follows, run sideways and he runs round it while it turns after him, run at it and it backs off.
- It follows the floor under him, not his jumps (when he flies or falls it goes with him). What it looks at runs a little ahead of him, and towards foes.
- A wall between: it swings round to the free side; only then does it come nearer. His back to a wall: it rises and looks down.
- Left and right (arrows, D-pad) turn it by an eighth of a circle, up and down take it nearer or farther, V or the pressed right stick put it behind
  him; the mouse and the right stick turn it freely, and it then lets the player be for a second.
- **It never leans, and its lens never changes.** By itself it turns at most 1.15 radians a second (2.2 when a wall is at its back).
  The first camera leant by up to 11 degrees: a shake set `rotation.z`, and Babylon's `TargetCamera` then kept an `upVector` that was no longer upright.
  So: angles set outright, no roll, no kick. The tremble at hard blows only moves it by centimetres and can be turned off.

## The chase (`runner.ts`, `course.ts`)

After *Subway Surfers*: three lanes, on and on, faster with every metre (9.5 to 16 m/s), and somebody behind.

| Who runs | Who comes after |
|---|---|
| the Kid | the Mutant |
| the Mutant | the Ninja |
| Sean | Rastaman |
| the Ninja | Sean |
| any of the monkeys | Jan |

| Key | Xbox | |
|---|---|---|
| A D, ← → | left stick, D-pad | one lane to the side |
| W, ↑, Space | A, stick up | jump |
| S, ↓, C | B or X, stick down | slide; in the air: down at once |
| V held | LT held | look back |

- **The lead** is what it is about (the bar at the top). Whoever runs is a little faster (0.6 m each second), but a jump costs 0.7 m of it, a slide 0.5, a bump against a side 1.8, a
  stumble 5, running into a car or a container 8. He starts 8 m ahead: one stumble brings the other close, a second soon after and he is caught. At 40 m he has **shaken him off**: 1000
  points, everything counts once more from then on, and after five seconds the other is back, 15 m behind.
- **In the way**: low things to jump over, high ones to slide under, vans, cars and containers to go round, ramps up to the containers (one can run on them), and now and then a car that comes.
- **To pick up**: floppy disks (10 points, and 5 cm of lead), a magnet, spring shoes, a dustbin lid that takes one knock, a star for points twice over.
- `course.ts` deals all this out. It follows a way through itself, one lane at a time, along which nothing stands that cannot be jumped over or slid under; `test/course.test.ts` runs 180
  courses of 4 km to see that it holds. The first 60 m are empty, every six to nine rows there is a rest, the rows come closer over the first 1.9 km.
- Two streets, `chase` and `chase_east` (`blender/levels/chase.py`): 240 m in six pieces; the pieces one has passed go to the far end, lamps and fires with them. What stands in the way is in
  `blender/levels/hurdles.py`; the order there is the order of `KINDS` in `course.ts`.
- The best score is kept for each runner and street. For tests: `/game/?play&who=kid&level=chase`.

## Light

`Toon.many` (`render/toon.ts`; the game turns it on, the demo's shaders stay as they were) works out the sixteen nearest lamps for every point: place, reach,
colour, and a cone for street lamps. Babylon's own lights stop at eight a material. Moon and sky give half of what they did, so the lamps have something to
light. `beams.ts` draws the light in the air. A lamp in a level is a lamp in Blender; `cone=1` (`post_lamp` in `common.py`) makes it a street lamp.

## Loose things (`things.ts`, `slice.ts`)

Crates, boxes, drums, dustbins, cones, tyres, rubbish bags and balls, about a hundred a level: those of the level (`thing()` in `common.py`) and heaps along its walls,
the same each time. The physics are Havok's (`@babylonjs/havok`), stepped by the game so that they stop and slow down with it.

- **The sword cuts them where it passes**: the mesh is cut along the plane of the stroke, each half gets a lid of its inside's colour and a hull of its own, and can be cut again.
- Fists, foes, falls and blasts smash them: the same cut, any way at all, several times. The pieces lie for some twelve seconds.
- Anyone who walks into one pushes it, by weight. One can stand on the heavy ones. Thrown, they hurt; wood and card burst. Some hold a heart.
- Somebody beaten with fists or a crate falls over whole; only blades cut people.
- **Carrying** (`hero.ts`: `bear`, `seize`, `carryPose`): heavy things over the head on straight arms, the rest before the chest. Where the thing is follows from his shoulders, the length of
  his arms and its size; then the palms are laid on its sides, the fingers round it, and he leans a little. The same for all three of them.
- Fixed still: the walls of tyres, cars, stalls and burning drums.

## Levels

| Level | From | Boss |
|---|---|---|
| Year 2035 (`alleys`) | the demo's alley, street and wrecks, the Wildhorse | the mutant |
| East City (`eastcity`) | Core's streets and shrine at pink dusk | Scotty |
| Rooftops (`rooftops`) | Core's roofs, over the city | Sean; for Sean the Ninja |
| Palace swamp (`swamp`) | Core's palace swamp, tree houses | Rastaman |

They are built by script: `blender/levels/` (`common.py` the parts, `paints.py` a palette for each, a file for each
level), from the same bricks, walls and cars as the demo's sets and Core's (`blender/stages/`).

```sh
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python blender/build_level.py -- swamp
```

writes `assets/levels/<id>.glb` and `.json` in a few seconds. The level is cut in cells of 30 m so that what is
behind you is not drawn. What stops a body is a material of its own (`collide`), never drawn. Marks in the
`.json` say who stands where: `start`, `foe_<kind>_<n>`, `boss_<kind>`, `kid`, `heart_<n>`, `gate_<level>`.

## Code (`apps/web/src/game/`)

| File | |
|---|---|
| `game.ts` | one level being played: foes, shots, hearts, kid, gates, score |
| `player.ts` | the fighter: walking, climbing, strokes and punches, the great leap, picking up and throwing, whom he turns to |
| `chase.ts` | the camera |
| `runner.ts`, `course.ts` | the chase: running, being run after; what comes towards one |
| `things.ts`, `slice.ts` | loose things: physics, cutting, smashing |
| `input.ts`, `controls.ts` | keys, mouse and controller; the screen that says what does what |
| `hall.ts` | the two floors of the start screen: lamp, cone, ground, sign |
| `team.ts`, `toys.ts` | the monkeys: names, lines, what they throw and how it breaks |
| `beams.ts` | light seen in the air |
| `hero.ts`, `moves.ts` | his figure: clips move all of him; in a stroke his hands follow a list of positions and his trunk turns with them |
| `foes.ts` | what each foe can do, and how he makes up his mind; two at most strike at once (three on Hard) |
| `solid.ts`, `nav.ts` | walls and floors; the way through a level for the foes |
| `place.ts`, `sky.ts`, `fire.ts`, `fx.ts`, `sound.ts`, `hud.ts` | the level, its sky, fires, blood and sparks, sound, bars and map |

Core's people, sounds, music and the DiMaga sign are copied in by `tools/sync-core.sh <path to Core3D>` (`assets/core3d/`), so this
repository builds by itself. Scotty, Fatsy and Willy never walked in Core: here Manolo lends them his legs.

## What went wrong on the way

- **The way through a level led through walls.** Squares of half a metre say nothing about a wall between them:
  every step beside something is now tested as wide as a man, low and high, and a little past both ends (the squares lie in
  line with the walls, and a line that ends exactly on one does not hit it).
- **Steps**: what the way takes for a step must not be higher than what a body can walk up.
- **Rails**: one stumbled off every plank. A bridge's ropes hold now, and stairs are open at their foot only.
- **The camera** looks through rails and ropes one cannot see (`Place.sight`); what it looks at must itself stay out of the walls.
- **Carried things stood in the hands wrongly**: they hung at a fixed height, the right hand still held a sword that was not there, and the fingers went through the wood.
- **Crates, cars and tyres could be seen into**: a mesh made at run time has to be told which side of a triangle is its front (`sideOrientation`, copied from one of the file's), and where faces
  were wound the wrong way round in Blender they had to be turned.
- **Copies left out of the picture**: after `bakeTransformIntoVertices` the box round a mesh was still where it stood in the file (`refreshBoundingInfo`); the disks showed only their outlines.
- **Paint piled up**, some sixty materials a level: those made here for a level are not in the file's own list and have to be disposed of one by one (`Place.dispose`).
- **Tests without a picture** must still let the figures' clips move on (`scene.animate()`), or memory fills up.

A bot has played the four levels, start to gate: kid, boss, every heart and every gate reached; another ran the chase for 1.9 km on three courses without a stumble.
Who does nothing in the chase is caught after ten to fifteen seconds.
