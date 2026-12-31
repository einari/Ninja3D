# NINJA 3D: how it was made

*Ninja 2* is a story told in 356 hand-drawn pictures and twelve scene routines. Ninja 3D tells it again
in 3D without retelling it: the routines of 1996 still run and still decide what is shown when; the 3D
side only decides how it looks. These pages say how that was done, why, and what went wrong on the way.

They follow the method of CORE 3D (`DiMaga/Core3D`), which did the same for a game: keep the original
running, measure everything against it, build the new with scripts, and check the new against the old
with pictures side by side.

The result runs at https://einari.github.io/Ninja3D/.

![The demo, 1:18 in](images/demo-head.jpg)

## The four apps

| | |
|---|---|
| `/` | the demo, told again in 3D (key C: the picture of 1996 beside it) |
| `/scrub/` | the whole demo, 1996 and 3D side by side on one timeline ([checking](checking.md)) |
| `/viewer/` | the cast, every clip, the pictures each was made after, in any of the places ([characters](characters.md)) |
| `/game/` | third person, four levels and a chase, both casts ([the game](the-game.md)) |

## Start here

| Page | Answers |
|---|---|
| [From 2D to 3D](2d-to-3d.md) | What is the idea? What is kept, measured, built anew? |
| [The demo underneath](the-demo-underneath.md) | How does a demo of 1996 drive a 3D picture? What is the display list? |
| [The original data](original-data.md) | What is in `NINJA2.000`? What is in `raw/`, and how is it made? |

## People

| Page | Answers |
|---|---|
| [The look](the-look.md) | Why cel shading and ink, and how painted flat materials, skies and clouds are made |
| [Characters](characters.md) | How are the ninja, the kid and the mutant sculpted, painted and skinned in Blender? |
| [Animation](animation.md) | How does a clip copy a picture group of 1996, and stay in step with it? |

## Places and pictures

| Page | Answers |
|---|---|
| [Sets](sets.md) | How do seven paintings become one alley? Where do the cameras stand? |
| [Logos](logos.md) | How are the title cards, the NINJA logos and the credits set as real lettering? |
| [Shots](shots.md) | How is each scene filmed? Light, fades, flashes, the cut, effects |

## The game

| Page | Answers |
|---|---|
| [The game](the-game.md) | How do the demo's cast and Core's meet in a third-person fighting game? Levels, foes, tools |

## Working on it

| Page | Answers |
|---|---|
| [Checking](checking.md) | How do we know the 3D one tells the same story at the same time? |
| [Lessons learned](lessons-learned.md) | What went wrong, and what that teaches |
| [Publishing](publishing.md) | How do the app and these pages get onto GitHub Pages? |

## The pipeline in one picture

![From NINJA2.000 to the 3D picture](images/pipeline.svg)
