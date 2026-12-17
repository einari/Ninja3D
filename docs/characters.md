# Characters

Three people tell the story: the ninja, the kid, the mutant. Each is one Python module in
`blender/characters/` that Blender runs headless:

```sh
tools/build-models.sh characters ninja            # sculpt, paint, skin, animate, export: about 35 s
tools/preview/preview.sh ninja views               # workbench pictures from four sides and of the head
```

Out come `assets/characters/<id>.glb` (mesh, skin, textures, clips) and `<id>.json` (height, triangles,
and for every clip its title, length, loop, events and the picture group of 1996 it copies), plus
`blender/out/<id>.blend` to open and look at.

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
enormous shoulders and chest over a narrow waist and long thin legs; a skin-tight navy suit; a red hood
over a dark mask with two red eyes, its two long tails flying; a red sash knotted at the front left; the
forearms and hands wound in bandages; a long sword on the back, the hilt over the right shoulder.

- **Body and legs**: a bare body (`bare_body`, chest 1.12) painted as suit, a seam down the back; the
  forearms carry a bandage pattern: a 3 cm strip wound round the arm's axis, edges darker, each turn
  overlapping the last (`wraps()` in the module). The hands are wound the same way.
- **The hood** is a shell: the skull and neck field, grown by 12 mm and hollowed by 3 mm, with an oval
  cut where the face looks out. Folds gather round the neck, a knot sits at the back.
- **Tails and sash ends** are ribbons (`core3d.locks`, made for Sean's hair in CORE 3D) on bone chains, so
  the wind and the body's motion swing them.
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
- **The ninja** is purple, not navy, under the red hood; the hood's opening is wider; his eyes glow red
  through the mask as slanted slits.
- **The kid** is a cartoon boy: the head 1.78 times a man's, nearly as wide as his shoulders; big oval eyes
  painted white with a blue iris, ringed in ink, on bulges of the face; thick brows lifted in fear; yellow
  hair; his mouth open when he is held.

## How they are checked

`tools/preview/preview.sh <id> views` renders each character in Blender's workbench from four sides and
the head close, and puts them on one sheet; `anims` renders six moments of every clip. Those sheets were
looked at next to the contact sheets of 1996 after every change. The viewer takes a frozen pose and a
camera in its URL (`/viewer/#mutant/roar/0.6/head`), which is how the faces were tuned in the cel look the
demo has. [Checking](checking.md).
