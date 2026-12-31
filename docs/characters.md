# Characters

Three people tell the story of 1996: the ninja, the kid, the mutant. Each is one Python module in
`blender/characters/` that Blender runs headless. The game adds more: the eleven monkeys and Jan, built the same way
(see [the team](#the-team-the-monkeys) below), and Sean, Scotty and the others of CORE 3D, which are brought in
ready-made from that project (`assets/core3d/characters/`, by `tools/sync-core.sh`) and not built here.

```sh
tools/build-models.sh characters ninja            # sculpt, paint, skin, animate, export: about a minute
tools/preview/preview.sh ninja views               # workbench pictures from four sides and of the head
```

Out come `assets/characters/<id>.glb` (mesh, skin, textures, clips) and `<id>.json` (height, triangles,
and for every clip its title, length, loop, events and the picture group of 1996 it copies), exported
from `blender/characters/<id>.blend`.

## The Blender file is the source

`blender/characters/<id>.blend` holds the character: rig, skinned and painted mesh (textures packed), and one
action per clip. What the game is told about a clip (title, source pictures, loop, events, the sword in the
hand) is the action's custom property `n3d`; its length is the action's frame range.

| command | what it does |
| --- | --- |
| `tools/build-models.sh characters ninja` | exports the file as it is to `assets/characters/ninja.glb` and `.json`. No script runs. |
| `... ninja --anims [--only=land,fall]` | bakes the clips of `ninja.py` into the file again, then exports. A clip changed in Blender since the script wrote it is kept (its keys no longer match the mark `n3d_hash` the script left); the build says which. |
| `... ninja --generate` | makes the mesh from the script again as well. Hand work on the mesh is lost; clips changed by hand are carried over. |
| `--force` | lets the script overwrite clips changed by hand too. |

Working in Blender: open the file, pick an action in the Action editor, pose and key, save, export. A new
action made by hand becomes a clip of its own name. `tools/blender/roto.py` leaves the camera `RotoCam` looking
through a shot's camera with the 1996 picture behind it, and `--pose ... --key a,b` writes a fitted pose into
a clip (eased in and out) and saves the file.

![The cast from four sides](images/cast.jpg)

## The kit

The kit is CORE 3D's, copied whole into `blender/core3d/` (see its own docs for the details). In short, a
character is made of *pieces*:

```python
G.Piece('hood', field, paint, weights, tris=4200, out=H.out, inv=H.inv, uv=1.1)
```

- **field**: the shape as a signed distance field on a voxel grid (`core3d.sculpt.Field`): ellipsoids,
  cones, capsules along the bones, blended with smooth minimum and maximum, carved, warped with ridges for
  folds. Bodies come from `figure.bare_body` and `torso_field`; heads from `figure.head_sculpt` with a
  `Face` of a dozen proportions (jaw, chin, brow, cheek, nose, lips, scowl).
- **mesh**: OpenVDB turns the field into a fine sculpt (100,000 to 280,000 faces a piece); `lowpoly`
  retopologises it to the game budget (2,000 to 9,000 triangles a piece).
- **paint**: a function of the sculpt's points, normals, ambient occlusion and cavity, returning colours.
  Cloth, skin, wraps and seams are all computed, then baked onto the game mesh with a normal map.
- **weights**: per vertex bone weights; by default from the nearest point of the body's proxy.

The rig is `core3d.rig.humanoid`: a parametric skeleton (hip height, torso, neck, head, shoulder width,
arm and leg lengths, stance, hunch) with IK legs and arms, fingers, a jaw, and extra chains for tails and
hair that `core3d.dynamics` swings after the body moves.

## The ninja

`blender/characters/ninja.py`, 56,374 triangles, 2.13 m, 19 clips. Remade from nothing in round 8, from the pictures
of 1996 alone, on the kit he shares with the kid and the mutant (`core3d/people.py`).

- **Build**: a superhero's: shoulders like a yoke, a small waist, long legs, big wrapped fists. The planes that catch
  the light (shoulders, chest, thighs, calves) are cut out as flat shapes in the paint, as he is drawn.
- **Scarf and sash**: solid cloth; the loop of the scarf stands round his face as a hood in the charge. The tails hang
  on chains. In 1996 they always fly to the right of the screen: the wind is +x seen from the front, -x from behind.
- **The sword** comes in three objects: `Ninja_sword` (sheathed on his back), `Ninja_sheath` (empty) and `Ninja_blade`
  (on the right hand's prop bone). A clip says which show (`props.sword`: `back`, `hand`, `draw`).

## The kid

`blender/characters/kid.py`, 34,165 triangles, 1.42 m, 10 clips. Remade from nothing in round 8, from aSEQ3_CHASE,
aSEQ4_CHASE and aSEQ5_MKID: a small face under a big mop of yellow hair, big oval eyes, the chin on the collar, a wine-red
sweater, light blue trousers, brown shoes too big for him. The street's pictures draw him half as big again and the alley's
do not: the shots scale him, not the model.

## The mutant

`blender/characters/mutant.py`, 68,651 triangles, 2.12 m, 23 clips. Made again from nothing, from the separated pictures in
`docs/frames/mutant/` only (the sections further down that name `HEAD_K`, `hunch` or the gauntlets' `bucket` tell of
the versions before it).

A giant bent under his own shoulders, the small head out in front of them: olive skin with every muscle drawn, a
violet vest hanging open on a strip of chest and belly, a skull of a face under a blue hood, thin legs, big tan shoes.

- **The face** (aANGRY, aSEQ17) is a ghoul's: no nose but the two holes of it, a heavy brow, lipless jaws. A yellow
  stripe runs from the crown to the chin, the hood blue beside it, a disc over each ear. The jaw is a bone (`jaw`, +X
  opens it: 42 degrees in the roar) with two rows of teeth and a tongue behind it; `brow` slides up and down, `eye.L/R`
  turn. `face(brow, jaw, look)` sets all of them.
- **The arms**: bare deltoid balls, grey gloves with four fingers' worth of joints (`grip()`), the blue bracelet with
  its dial on the left wrist only.
- **The vest** hangs on the trunk; its front panels are bones (`vest.L/R`, `vest(o)` throws them open), the collar's
  points go with them.
- **The claw at the lens** (aSEQ13, aSEQ21_CUT) is the wrist turned a quarter round its own axis: `hrotL=(-60, -90, 0)`.
- **His head in aANGRY** is in profile while his body is turned only part of the way there. Turned by the neck alone,
  the collar's right point stood in front of his mouth.

## The second version

Compared frame by frame with the drawings, the first versions were too dark, too realistic and wrong in
proportion. What changed:

- **The mutant's face** is the drawn skull: a bigger head (`HEAD_K 1.22`, stretched 1.38 high), a huge jaw
  and square chin, an angry brow low in the middle over deep sockets, cheekbones, a yellow face from brow to
  chin rimmed in blue, the creases inked. His mouth opens on teeth: the jaw is a bone, `jaw=(30, 0, 0)` in a
  pose opens it, and the roar, the laugh, the run and the cut all use it. His skin is the yellow-olive of the
  drawings.
- **The ninja** is navy (#001747, #000737 in shadow), purple-black only where a shot casts him so; his eyes
  glow red through the mask as slanted slits.
- **The mutant's face** (aSEQ17): a broad yellow stripe from the crown down over brow, nose and mouth, the
  hood blue beside it; black sockets with red eyes in them; a dark line round the lips.
- **Textures** are 3072 px a character (ninja, mutant): at 1536 the close-ups, where a chest fills the
  screen, were soft.
- **The kid** is a cartoon boy: the head 1.78 times a man's, nearly as wide as his shoulders; big oval eyes
  painted white with a blue iris, ringed in ink, on bulges of the face; thick brows lifted in fear; yellow
  hair; his mouth open when he is held.

## How they are checked

![The viewer at /viewer/#mutant: turn him, play any of his clips](images/viewer.jpg)

`tools/preview/preview.sh <id> views` renders each character in Blender's workbench from four sides and
the head close, and puts them on one sheet; `anims` renders six moments of every clip. Those sheets were
looked at next to the contact sheets of 1996 after every change. The viewer takes a frozen pose and a
camera in its URL (`/viewer/#mutant/roar/0.6/head`), which is how the faces were tuned in the cel look the
demo has. [Checking](checking.md).

## Measured again on the pictures (third pass)

- **The kid** is a cartoon: head and hair are 45 percent of his height in aSEQ3_CHASE and aSEQ5_MKID. `HEAD_K`
  2.4, hips at 0.43 m, a trunk of 0.34 m. He was built with a grown boy's proportions.
- **The mutant** (aSEQ13) is as broad over the shoulders as he is tall: `shoulder_w` 0.76, the trunk three
  times a man's width, arms 3.3 times a man's girth with a deltoid ball of 27 cm. The vest covers the trunk
  from collar to belt and hangs open on a strip of chest and belly; the shoulders are bare. The gauntlets are
  buckets from the middle of the forearm to the wrist (a piece of their own, `bucket`), the hands as wide as
  the buckets, the blue cuff on his left arm. `figure.bare_body` and `proxy_field` take `box`, the half width
  the trunk is taken from: at 0.40 a trunk this wide was cut off flat.
- Still not as drawn: the vest's edge at the shoulders is ragged, the legs are thicker than the thin ones of
  aSEQ13, and the head is sunk so far that it can only be seen in profile from in front (see aANGRY).

## Ninja, eighth pass

(History: this is the model before the remake of round 8.)

Read again from aSEQ1_NINJA, aSEQ7_BODY/HEAD, aSEQ11, aSEQ12 and gSEQ20:

- A wedge: `torso_field(waist=0.7, lats=1.35)` (new parameters, 1.0 for the others), arms 1.8/1.9, shoulders 0.375.
- The sword reaches from above his head to below the knee (`SWORD_BLADE` 1.55, `SWORD_GRIP` 0.4, the guard at
  the shoulder).
- Scarf and sash each end in two tails of four bones, 0.6-1 m. All four share one `SWAY` (same cloth, same
  wind) and differ only by `Chain.delay`, so they move alike and never in step. The gusts are one slow swell
  a round (`windy`).
- The sash is a band high on the waist; the knot is on his left side, a little behind, where the sheath
  crosses the hip; the tails leave it straight out behind him so a side wind cannot carry them through him.

## Kid, ninth pass (redrawn from aSEQ5_MKID)

(History: this is the model before the remake of round 8.)

Colours counted on the close picture and written through `tools/look/paint.py --exposure 1.1` (a texture's
colour is squared twice on its way to the screen). Hair: a smooth yellow mop over the whole top of the head
(sculpted with the scalp), plus a second mesh, the **flame**, on its own bone - the chase sprites draw his hair
flying back in points; `run`, `hop` and `afraid` let it out, a shot can switch it off with
`actor.size('flame', 0.001)`. Head 1.9, wide; big whites with small pupils rolled up; button nose; hands and
shoes bigger. `Actor.night(k)` sinks a figure into the dark (the dead kid and the remains at the end).
Mutant: colours through paint.py too; new clip `lunge`; `stance` is square to the camera.
Ninja: head 1.14; `cross` folded level.

Mutant, sweep 3 second half: the face paint is a stripe (crown to upper lip, broadest at the cheekbones), blue
jaw, slit eyes. `Face(rigid=True)`: the whole head on the head bone alone and lips that part cleanly to the
corners - use it for a head that roars or is cut off. `Look.skinAdd` lightens skin and wraps alone.

## Round 6

- **Kid**: the big-head look of 1996 is big HAIR on a small face. Measured on aSEQ5_MKID: face 23 px across,
  shoulders 33, hair 43. `HEAD_K = 1.65`, HeadSpace width 1.1, `HEAD_AT = 0.55` (chin on the collar), mop
  `Ell((0, 0.014, 0.064), (0.146, 0.148, 0.122))` (wider and it reads as a sombrero). 1.42 m.
- **Mutant**: vest shell `|core - 0.062| - 0.04`, out to 0.3 along the upper arm. Clip `bound` (street chase,
  pictures 33-37); `lunge` leans 26 degrees, not 48.

## Round 9

- `Actor.limb(bone, mid, end, lay)` shows one limb alone, cut off at `bone`, lying where `lay` says; `Effects.stump(at, normal,
  radius, which)` is the cut face. The fog scene uses three copies of the mutant (`mutant`, `mutantTop`, `mutantRest`).
- The cuts (`render/cuts.ts`) are curves on the picture, not planes through the body: if the mutant's `cut` clip or its camera
  changes, trace `CUT_STILL` and `CUT_OPEN` in `shots/alley.ts` again.
- The ninja's `charge`, `tuck`, `fall` and `tumble` follow aSEQ14, aSEQ16 and aSEQ11 picture by picture.

## Round 15

- **The mutant's wrinkles** are not in the model: his head is smooth, and `apps/web/src/render/wrinkles.ts` folds it on the screen (shape, light and
  line together). A wrinkle lies across the pull of the muscle that makes it: brows down and in (corrugator, procerus) pinch the root of the nose and
  fold the skin out and up over each eye; a raised upper lip folds the side of the nose, each side by itself. Skin slides before it folds: every crease
  has an `onset`. `face()` works the pull out from `vee`, `brow` and `lip`; there is no dial for wrinkles. It is carried by the bones `furrow.L/R`
  (no skin on them): 1 cm sideways = full `knit`, 1 cm up = full `snarl`. Smooth: surprise, squint, stance, laugh, cut. Folded: growl, most in the scream.
- `Ninja_cross` also holds a skin over the legs with the tower's pale light (`LEG_LIT`). Parts named `_cross` are left out when a clip is set on
  the floor (`blender/build.py`): unseen in every other clip, they held him up.

## Round 14

- Ninja, `cross`: the arms are a sculpture of their own (`arms_field`, `xhand_field`, part `Ninja_cross`, on the chest bone), shown only with the clip prop
  `cross`; his own arms are shrunk away (`scale` of `upperarm`). Points are given as `X(u, w, z)`: right in the picture, towards the camera, height.
- (until round 15) Mutant's folds: `CREASES` and `fold_h` raise the skin of the head itself. A vertex belongs to `furrow.L/R` by as much as it stands out, so moving that bone in by
  `FOLD_H` flattens the forehead: `furrow` 1 squint, 0 smooth.
- `lipup` is now `lipup.L/R`; `lip` may be a pair (his left, his right). The upper teeth go half the way with it. The eyes' outline is `EYE_X/UP/LO`.
- Shadow colours (toon.ts): yellow paint turns orange and olive skin brown as the tone falls, in every scene.

## Round 13

- (until round 14) Ninja, arms crossed (`cross`): the left forearm lies in front, its hand tucked under the right arm; the right hand lies on top, over the left
  upper arm. The wrists are placed in the air (`hwL`, `hwR`), so BASE's `rel` has to be dropped. `Ninja_cross` is a dark sleeve over the left
  forearm (1996 draws no wraps on it), shown only with the clip prop `cross`.
- Sword: hilt 0.56, blade 1.76, sheath 1.94 m.
- Mutant, head read again off aANGRY and gSEQ21_HEAD: the jaw's back edge drops straight; cheek and jaw one dark plane with one lit wedge, the
  cheekbone; wider yellow in profile; seven broad teeth; the whole neck in dark olive. `lip` and `low` may be negative: the lips closed over the teeth.
- His colours change with the scene, by the shot's `cast`: navy in `surprise`, blue and brown in `head`, violet elsewhere.

## Round 11

- (until round 14) **The mutant's folds** are a mesh of their own (`FOLDS`, `furrow_field`): tubes laid on the skin, on the bones `furrow.L/R`,
  which draw them into the head when he is calm. `brow` is now `brow.L/R`; `lipup` and `liplow` part the lips.
- `face(brow, jaw, look, tilt, vee, furrow, lip, low)`: `vee` slants the brows (degrees), `furrow` 0..1 is how far the folds stand
  out, `lip` and `low` draw the lips off the teeth (metres).
- The ninja's `stride` hangs his thighs wider than his hips, so that each leg stands upright over its foot.

## Round 10

- Four fingers on every hand: index, middle, pinky and thumb (`Hand.FINGERS` in core3d/people.py, `FINGERS` in mutant.py). There is no `ring` bone.
- Hands: a pose may say where the fingers point (`fingL/R`) and where the palm looks (`palmL/R`), in armature space with x outward on both sides; (0, -1, 0) is a palm to the viewer. The skeleton needs `palm` in its `params` (all three have it). Half of the turn goes to the forearm. `fan(HAND, L, R)` spreads the fingers.
- Ninja: the sleeve under the bandage is cut away (`under` in `build_mesh`), or it comes through when the wrist turns.
- Mutant: the shoulder joint is at x 0.635, the vest barrel 1.2 m across; its armholes are cut a little smaller than the shoulder muscle, with a thick hem, so the arm stands in the vest in every pose.

## Round 17

- `low(up, down, fwd, out)` in `ninja.py`: shoulders raised and widened, head and neck lowered and brought forward. Every action pose has it;
  `stand` and `cross` do not. Negative `down` lifts the head (`lookback`).
- Folded arms are a weave: left forearm on top, left hand hidden in the right armpit, right hand out on the left arm.
- Facing someone, use `crouch`: `stand` is twisted 50 degrees at the hips.

## Round 16

- **Ninja**: the crossed arms and the fingers traced from aSEQ7_HEAD; a narrower face, thin red eyes under a scowl, a thinner scarf. `raise` has the prop `sheath: false`.
- **Mutant**: `face(..., fright, pain)`; the depth of `furrow.L` and `furrow.R` tells the shader how much of each (render/wrinkles.ts). `cut` is keyed picture by picture.
- **Kid**: `cornered` leans less, so that his head stays before the planks.

## The team ("the monkeys")

Twelve more for the game, after the drawings on DiMaga's first web site: Eivind, Jack, Joachim, Mikael, Ole Petter, Kim, Stein, Einar, Sigurd, Roar,
Chester, and Jan the villain. Sigurd had no drawing: he is made after his photo, with long hair, leather jacket, chains with keys, and a mug.

| `blender/characters/` | |
|---|---|
| `team.py` | one body, head, hair and set of clothes, all of it in numbers (`BASE`), in the style of the kid: big head, four fingers |
| `cast.py` | the numbers of each: hair, face, clothes, prints on the shirts, how he stands |
| `team_things.py` | chains and Sigurd's mug (an object of its own, `Sigurd_mug`: gone from his hand when he throws it) |
| `team_moves.py` | sixteen clips for all of them: stand, walk, run, hop, fall, slide, trip, fists, punch, throw, wind, hurt, die, afraid, cheer, laugh |

About 29,500 triangles each (Sigurd 46,700 with his chains), 1.6 to 1.8 m, some 2.2 MB a file. `tools/build-models.sh characters sigurd --generate` makes one of them again.
Their arms are 0.44 m long, the ninja's 0.56: positions of hands made for him are scaled by that (`Hero.size`).
