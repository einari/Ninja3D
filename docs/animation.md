# Animation

## One clip per picture group

Every animation in *Ninja 2* is a group of consecutive pictures. Every clip in Ninja 3D is made after one
group and says so: its `source` in the character's JSON is the group's symbol.

| Character | Clip | Source | What it shows (and, where written, what 1996 draws) |
|---|---|---|---|
| ninja | `stand` | aSEQ1_NINJA | Stands above the city, breathing hard. 15 pictures in a loop on the rock, the wind in his tails |
|  | `cross` | aSEQ7_BODY | Arms crossed. arms crossed on the tower |
|  | `walk` | aSEQ22_NINJA | Walks. walks away into the fog (also: the legs walking in, aSEQ6_LEGS) |
|  | `stride` | aSEQ6_LEGS | Steps in, turns to face him, stands astride |
|  | `lookback` | aSEQ22_NINJA | Looks back. its first picture, held six seconds: his back to us, looking over his shoulder |
|  | `crouch` | aSEQ9_NINJA | Ready to jump. 4 pictures twice (ready), then 14: down into a crouch, up like a shot, straight as a spear, out of the picture |
|  | `leap` | aSEQ9_NINJA | Leaps. 4 pictures twice (ready), then 14: down into a crouch, up like a shot, straight as a spear, out of the picture |
|  | `tuck` | aSEQ11_NINJA | Shoots up |
|  | `fall` | aSEQ11_NINJA | Opens his arms. 30 pictures: arms spread in the air |
|  | `tumble` | aSEQ11_NINJA | Wheels his arms |
|  | `land` | aSEQ12_NINJA | Lands. 35: head first, flat on the ground, up, and he beckons |
|  | `guard` | aSEQ14 | Ready to fight. he comes on, fists ready |
|  | `charge` | aSEQ14 | Runs at him. runs at the camera, hunched, the fists pumping |
|  | `rush` | aSEQ16 | Runs at him, close |
|  | `draw` | gSEQ18_ATTACK | Leaps with the sword. the sword from the back, held before the eyes |
|  | `slash` | aSEQ19 | Slashes. the cut (in 1996 only its white arc is drawn) |
|  | `raise` | gSEQ20_STAND | Raises the sword. the sword raised over the beaten mutant |
|  | `slide` | the game (no picture of 1996) | Slides under |
|  | `trip` | the game (no picture of 1996) | Stumbles |
| kid | `run` | aSEQ3_CHASE | Runs. running for his life, leaning far forward |
|  | `hop` | aSEQ3_CHASE | Leaps |
|  | `cornered` | aSEQ5_MKID | Cornered at the fence |
|  | `cower` | aSEQ6_LEGS | Cowers |
|  | `lie` | gSEQ22_BACK | Lies dead. lying where he fell |
|  | `afraid` | aSEQ3_CHASE | Afraid. running for his life, leaning far forward |
|  | `stand` | the game (no picture of 1996) | Waits |
|  | `slide` | the game (no picture of 1996) | Slides under |
|  | `trip` | the game (no picture of 1996) | Stumbles |
|  | `cheer` | the game (no picture of 1996) | Is glad |
| mutant | `stance` | aSEQ13 | Squares up. the fight: he stands, growls, roars |
|  | `run` | aSEQ4_CHASE | Chases. the lumbering chase |
|  | `lunge` | aSEQ3_CHASE | Lunges for the kid |
|  | `spring` | aSEQ3_CHASE | Springs after him |
|  | `bound` | aSEQ3_CHASE | Bounds over the mound |
|  | `reach` | aSEQ5_MKID | Reaches for the kid |
|  | `loom` | aSEQ6_LEGS | Looms over the kid, then turns to look behind him |
|  | `surprise` | aANGRY | Hears something. he hears something, turns round |
|  | `turn` | aSEQ8 | Stands over the kid, back to us. he hears something, turns round |
|  | `beaten` | gSEQ20_STAND | Stands, cut |
|  | `rise` | aSEQ15 | Looms, growling. the fight: he stands, growls, roars |
|  | `roar` | aSEQ17 | Roars. the fight: he stands, growls, roars |
|  | `laugh` | aSEQ21_LAUGH | Laughs. he laughs; the cut is drawn across him, he screams, he falls apart (see [shots](shots.md#the-cut-and-the-head)) |
|  | `cut` | aSEQ21_CUT | Cut through. he laughs; the cut is drawn across him, he screams, he falls apart (see [shots](shots.md#the-cut-and-the-head)) |
|  | `dead` | gSEQ22_BACK | Lies dead. what is left |
|  | `stand` | the game (no picture of 1996) | Stands ready |
|  | `walk` | the game (no picture of 1996) | Walks |
|  | `hook` | the game (no picture of 1996) | Strikes, right |
|  | `hookl` | the game (no picture of 1996) | Strikes, left |
|  | `slam` | the game (no picture of 1996) | Slams the ground |
|  | `leap` | the game (no picture of 1996) | Leaps |
|  | `slide` | the game (no picture of 1996) | Slides under |
|  | `trip` | the game (no picture of 1996) | Stumbles |

The clips marked *the game* (`stand`, `walk`, `slide`, `trip`, the mutant's `hook` and `slam`, the kid's `cheer`) have no picture to copy; they exist for [the game](the-game.md). The eleven monkeys and Jan have sixteen of those each ([characters](characters.md#the-team-the-monkeys)).

![1996 above (aSEQ12_NINJA, 35 pictures), the clip `land` below](images/clip-land.jpg)

## How a clip is written

As in CORE 3D, a clip is code in the character's module: key poses built from a few helpers, and a timeline
through them.

```python
FLAT = M(lie_front(s, hands=((0.9, -0.1, 0.3), (0.9, -0.1, 0.3)), head=(-4, 0, 0), spread=0.24), P(loc=(0, -0.2, -0.9)), G.OPEN)
CALL = M(TALL, P(chest=(-6, 0, 10), head=(-8, 0, -14)), H(L=(0.2, -0.02, -0.92), R=(0.1, -0.85, 0.2)), G.FIST, ...)
add('land', 'aSEQ12_NINJA', 4.9, spline((0, DIVE), (0.11, FLAT, 'cut'), (0.3, TWITCH), ..., (0.82, CALL), (0.88, BECKON), (1.0, CALL)),
    title='Lands', events=[(0.1, 'impact')])
```

- `P(...)` sets bones (Euler degrees), the root (`loc`), IK feet (`ikL`, `ikR`) and hands; `M(...)`
  merges poses; `arms(s, L=..., R=...)` places the hands in reach fractions from the shoulders;
  `G.FIST`, `G.GRIP`, `G.OPEN`, `G.CLAW` close the fingers.
- `spline` runs through the keys with the motion's own easing; `'cut'` jumps, `'stop'` comes to rest.
- `gait(...)`, `breathe(...)`, `shake(...)`, `lie_front`, `lie_back` are the kit's procedural motions.
- After the bake the dynamics swing the chains: the ninja's tails and sash ends, the kid's quiff. Each clip
  has a wind: the intro's gusts blow from his left front, the fall's from below.

Keys are placed where the pictures turn: the landing's dive lasts the first 11% of its 35 pictures, he lies
flat until 72%, is up by 82% and beckons twice. The share of the clip is the share of the pictures.

## A real run

The first runs were CORE 3D's walking `gait` sped up: both feet never left the ground at once and the
arms swung like a walker's. `moves.run()` is a running cycle from the four keys animators use: contact (the
front foot lands ahead of the hips), down (the body lowest, the knee bent), passing (the free foot tucked up
high behind, coming through under the hips) and flight (both feet off the ground). Each foot is on the
ground for 30 to 36 percent of the cycle, so there are two flights a cycle; the swing foot follows a
Catmull-Rom curve through heel-kick, passing and reach; the arms pump against the legs with the elbows bent;
the body leans into the run. The kid sprints (stride 0.78 m, lean 24 degrees), the mutant lumbers (stride
1.6 m, low, claws out, mouth open).

## Posing, not playing

A Babylon `AnimationGroup` is never played. Every frame the shot calls

```ts
c.ninja.pose('land', share);            // share 0..1 of the clip, from the pictures of 1996
c.kid.run('run', seconds);              // or seconds, for clips that run on their own (loops in the wind)
```

and `Actor.pose` seeks the group to that moment. Switching clips cross-fades for the clip's `blend` time.
The sword is switched in the same call: `props.sword` of the clip, and for `draw` the moment of its
`draw` event.

Where the demo animates with the interrupt (`startAnim`), the share is `animShare` or `runShare` from the
counters. Where it counts pictures itself (the landing, the cut), the shot reads which picture the frame
draws (`pictureOf`). [The demo underneath](the-demo-underneath.md#from-counters-to-clips).

## Two people as one

In `caught` the kid hangs from the mutant's right fist. The kid is not parented to the mutant's bone (an
instance can't be re-parented into another skinned hierarchy cheaply); every frame, after the mutant is
posed, the shot reads the world position of his `hand.R` bone and places the kid under it (`hang()` in
`shots/alley.ts`).

## Posing over the pictures (rotomation)

`tools/blender/roto.py <ninja|kid|mutant> out.png <seconds>...` is how a pose is checked against 1996. For each
moment it asks the running page which clip the character is in, how far, and where the shot's camera stands
relative to him; the open Blender (through the "MCP for Blender" add-on, see `tools/blender/live.py`) poses the
last built character with the clip *as it is on disk* and renders him through that camera; the render is laid
over the frame of 1996 of that moment. Change a pose in `blender/characters/<id>.py`, run it again: three
seconds, no rebuild. `--web` adds the remake's own frame, `--fresh` asks the page again after a shot changed.

It leaves the Blender scene with the camera `RotoCam` looking through the shot's camera and the 1996 frame as
its background picture, so the pose can also be looked at, and tried by hand, in the viewport.

What it found in the first pass, and what is fitted with it now:

- the landing (aSEQ12): where he stands (`spot`), the dive with the fists out at his hips, the sprawl with the
  hands by his shoulders, the beckoning stance leaning back with the feet 0.7 m apart;
- the jump (aSEQ9): feet as wide as the shoulders and the arms held out; the squat upright with the knees
  splayed; the sprite is 180 rows tall, so he stands 1.6 m nearer than he did;
- the kid at the fence (aSEQ5_MKID): leaning back on the planks, arms out level; the camera 4.7 m off so that
  he is 135 rows tall, low at the right;
- the mutant's fighting stance (aSEQ13 is four pictures: square, swinging round, fists up twice), keyed on the
  times the pictures change;
- aANGRY: the camera is set from the head bone, square to the face, so the profile stays a profile;
- the street chase: the mutant's path, and both of them moving with the fraction of a picture (they moved in
  jerks of a picture, eight a second);
- aSEQ6_LEGS: he walks in from the left, side on; aSEQ8: he stands at the left, near the camera.

A camera that is set from a bone only moves after a rebuild (`--reuse-mesh`): the page poses the built file.

### Fitted in the fourth pass

- `stand` (aSEQ1_NINJA): weight on the left leg, the right foot set back and across, arms clear of the body.
- `stride` (aSEQ6_LEGS, new): the sixteen pictures as one clip; a foot plants, the other swings through, he
  stands astride with both legs upright. Both feet on one line: the camera is half a metre from them. He is
  drawn nearly twice his size there (scale 1.9).
- The mutant's vest hangs on the trunk alone (hung on the arms it flew open when the fists came up).
- Not right yet: the sword attack, the cut and the head.

### Fitting a pose by numbers (`roto.py --pose`)

`tools/blender/roto.py mutant out.png 103.9 --pose "M(P(hips=(22, 5, -24), ...), H(L=(...), R=(...)), G.FIST)"`
poses the open Blender with the expression instead of the clip (`BASE` is the clip's own pose at that moment;
`P`, `M`, `H`, `G`, `s` as in the character's script) and prints where each joint falls in the picture in
pixels, its distance from the camera, and which way the face and the crown point as the camera sees them
(`face 0,0,1` looks into the lens). Read the same joints off the 1996 picture and close the gap; no rebuild
between tries. Guessing arm targets by eye failed five times on the mutant's stance; with the numbers it took
a dozen tries.

What the numbers showed for the fighting stance (aSEQ13): the camera is at his knees, 2.2 m off, looking up;
he leans down at it with the trunk swung 40 degrees to his right. That alone gives the picture's boulder of
a left shoulder, the fists as big as his chest, the head below the shoulders and the legs to the corners.
Hand targets are in the chest's frame: once the chest is turned, "forward" is no longer at the camera.

The mutant's collar is a crescent behind the head, open to the front: as a ring it hid the face whenever the
head turned in it. His head is a fifth bigger (`HEAD_K` 1.12), as aSEQ15 measures it against the chest.
aANGRY's camera stands a quarter round to the front of the head, so the stripe and the near eye show.

### Fifth pass

- **Held poses stay still.** The spline that joins key poses kept its speed through a key even when the next
  key was the same pose, so a held stance swung past and came back: the ninja "waved" after landing, and other
  clips drifted at rest. A key whose neighbour is the same pose is now at rest (`core3d/anim.py`, `flow`).
- **`land` (aSEQ12_NINJA) read again at four times its size**: head first with the fists by his hips; the
  trunk crumples over head and shoulders with one leg still up; flat, one bounce, still; up on hands and feet;
  hunched on his feet facing us, big fists out at both sides; then his fighting stance, held: turned half to
  the left and leaning back, the right arm out level with the palm open, the left hand over his head. He is
  2.4 m up in the middle of picture 7 and 1.2 m in picture 8; he stands up a step nearer to us (drawn a sixth
  bigger standing). Lit in his full colours.
- **The sash flies with the scarf**: its end is three bones and as long as his forearm and hand, as light as
  the scarf's ends, one broad ribbon, not stopped by the body (pushed against it, it came out on the wrong
  side, into the wind). Still to do: in the intro, seen from behind, it hangs at the hip instead of streaming.
- **Bones scaled in one pose are keyed through the whole clip** (a scale keyed only where it was set held its
  first value from frame 0).
- The kid's head is `HEAD_K` 1.7 (was 2.4), legs and trunk a little longer.
- The mutant has no hood: a low padded roll behind the neck, the vest thicker, and no neck (the head sits on
  the chest).

### Sixth pass

- **In the air (aSEQ11_NINJA)** is three clips, played as 1996 plays the pictures: `tuck` (pictures 0-2 over
  and over for 4.3 s: drawn in on himself, one knee up, shooting up), `fall` (3-23 once: he opens his arms and
  holds them out level, legs trailing), `tumble` (24-27 over and over: he turns right round twice a second).
  Scarf and sash trail down behind him. He is lit in his full colours and the camera shows all of him.
- The sash's flying end is half as wide.
- The mutant's collar is only behind the neck (a quarter turn each side, tapering), and the vest is hollowed
  out where the head is and where it goes when he thrusts it forward: it lay through his jaw.

### Seventh pass

- **Mutant's laugh** is upright with the head thrown back, a heavy laugh twice a second (the two pictures of
  1996 change five times a second, a shudder that in the round reads as a frenzy).
- **The cut** runs by the clock (2.6 s), not by the picture: the last two pictures of 1996 turn about, and
  following them made him jump. He stops laughing, looks down, sinks forward, and at the burst his hands
  come up open. The red lines are drawn on his skin: `Toon.cut` gives up to three planes, and the cel shader
  paints red where a plane meets a character within a radius (each with a sweep, so it grows along him).
- **The ninja's charge** is bent forward with the shoulders up and the face lifted at the lens; the fists
  come an arm's length forward in turn. The shot puts a wide lens (1.15 rad) 0.7 to 1 m in front of his
  chest.
- **The kid's `lie`** is a dead still pose on his back, arms out. He has eyelids on a bone `lids`; the clip `lie`
  lets them out.
- **A bare body is taken from a box deep enough for it** (`bare_body(depth=...)`): the mutant's chest was
  sliced off flat half a metre in front of his hips, a plate with no pecs, and its inside showed through his
  open mouth.

## Eighth pass

- `tumble` (aSEQ11 pictures 24-28, 0.525 s): no turning over. Back to us, the left arm wheels right round
  behind him (hand scaled up as drawn), the right rocks, the legs pedal; `fall`/`tumble` slant the whole body
  (`root`). The shot takes the phase from the pictures, keyed at the middle of each.
- `stand` (aSEQ1, sixteen pictures of five ticks, 1.4 s): still for ten pictures, then one heavy breath -
  shoulders up and out, arms pushed from the sides. `opening.ts` keeps the clip in step with the pictures.
- `cross` fitted with `roto.py --pose` over aSEQ7_HEAD: `H` hand positions are measured from the shoulder, so
  to cross the chest x must be below about -0.55; elbows out and forward lay the forearms level.
