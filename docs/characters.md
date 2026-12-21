# Characters

Three people tell the story: the ninja, the kid, the mutant. Each is one Python module in
`blender/characters/` that Blender runs headless:

```sh
tools/build-models.sh characters ninja            # sculpt, paint, skin, animate, export: about 35 s
tools/preview/preview.sh ninja views               # workbench pictures from four sides and of the head
```

Out come `assets/characters/<id>.glb` (mesh, skin, textures, clips) and `<id>.json` (height, triangles,
and for every clip its title, length, loop, events and the picture group of 1996 it copies), plus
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

`blender/characters/ninja.py`, 28,700 triangles, 2.09 m.

From aSEQ1_NINJA, aSEQ9..12_NINJA, aSEQ22_NINJA, gSEQ7_NINJA and gSEQ18_ATTACK: a superhero's build,
enormous shoulders and chest over a narrow waist and long thin legs; a skin-tight navy suit that covers the
head; a red scarf wound round the neck and rolled round the face, over a dark mask with two red eyes, its two
long ends flying from a knot at the nape; a red sash knotted at the front left; the
forearms and hands wound in bandages; a long sword on the back, the hilt over the right shoulder.

- **Body and legs**: a bare body (`bare_body`, chest 1.12) painted as suit, a seam down the back; the
  forearms carry a bandage pattern: a 3 cm strip wound round the arm's axis, edges darker, each turn
  overlapping the last (`wraps()` in the module). The hands are wound the same way.
- **The head** is the suit's navy mask all over, lying close, with a tall oval where the face looks out. He
  has no red hood.
- **The scarf** is a thick loose loop of red cloth round the neck (two turns, tubes of 4 cm along rings in the
  hood's field), lying on the shoulders and standing up over the chin, knotted behind the neck where its two
  ends fly from. When he ducks his head between his shoulders the loop rings his face, which is what aSEQ14
  and aSEQ16 draw. The first two versions read those pictures as a red hood; aSEQ7_HEAD, aSEQ11 and aSEQ12
  show the dark head above the scarf.
- **The chest** is smooth: muscle 0.6 and three passes of blur. At 1.5 every pec and ab was a lump and the cel
  shading drew each of them; 1996 draws the chest in a few broad shapes.
- **The sword** is drawn long and broad (blade 1.1 m, 6 cm wide): at its true size it was a hair on the screen.
- **Tails and sash ends** are ribbons (`core3d.locks`, made for Sean's hair in CORE 3D) on bone chains, so
  the wind and the body's motion swing them. The sash's ends stop at the body (they went through his thigh); the scarf's ends fly free (stopped at the
  body they lay pinned down his back whatever the wind), and the sash band stands 2 cm off the suit. Every clip has its wind
  (`windy(x, y, up)`): in 1996 the ends always fly to the right of the screen, so which side of him the wind
  comes from depends on where the shot's camera stands.
- **The eyes** are the kit's eyes with a glowing texture: two red points in the dark of the mask.
- **The sword** comes in three objects, because the story needs it in two places: `Ninja_sword` (in its
  sheath on the back, from above the right shoulder to the left hip, 3.5 cm off the back), `Ninja_sheath`
  (the empty sheath) and `Ninja_blade` (grip and blade on the right hand's prop bone). A clip says which
  is shown (`props.sword` in its JSON: `back`, `hand`, or `draw`, which switches at the clip's `draw` event).

## The kid

`blender/characters/kid.py`, 25,600 triangles, 1.43 m.

From aSEQ3_CHASE, aSEQ4_CHASE, aSEQ5_MKID: a small boy with a big cartoon head (`HEAD_K = 1.32`), a wild
shock of orange-yellow hair, big blue eyes, a raspberry sweatshirt with long sleeves, jeans, chunky brown
shoes.

- **The hair** is two layers: a scalp shell painted as hair under the hairline, and 80 locks swept up and
  back from the crown and round the back. Without the shell the skull showed through between the locks
  from behind.
- **The face** has its brows lifted (`scowl = -1.2`): the kid is afraid in every picture he is in.
- **The shoes** are Sean's high-tops from CORE 3D (`core3d/sean_sculpt.py`), scaled short and wide.

## The mutant

`blender/characters/mutant.py`, 33,300 triangles, 2.20 m.

From aSEQ3..5, aANGRY, aSEQ13..17, aSEQ21: a giant hunched so far (`hunch = 30`) that the small head sits
low between mountains of shoulder; olive skin, every muscle drawn; a dark violet vest open over the chest,
padded over the shoulders, with a collar behind the neck; a blue helmet with a yellow face like a skull,
red eyes and blue discs over the ears; huge grey gauntlets, a blue cuff on the right one; dark trousers,
brown boots.

- **The vest** is a shell 3 cm off the torso *and* the deltoid masses, open where the torso faces forward,
  stopped at mid upper arm. Its first version was a shell off the torso only: the shoulders came through.
- **Vest weights.** The collar rises behind the head, so its vertices found the head as the nearest bone and
  flew off with every nod. The vest may only follow torso, clavicles and upper arms; what finds none of
  those follows the chest (`vest_weights`).
- **The gauntlets** are the kit's hand field made fat (`fat = 1.8`) with a cone for the cuff.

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
