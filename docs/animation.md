# Animation

## One clip per picture group

Every animation in *Ninja 2* is a group of consecutive pictures. Every clip in Ninja 3D is made after one
group and says so: its `source` in the character's JSON is the group's symbol.

| Character | Clip | Source | 1996 |
|---|---|---|---|
| ninja | `stand` | aSEQ1_NINJA | 15 pictures in a loop on the rock, the wind in his tails |
| | `cross` | aSEQ7_BODY | arms crossed on the tower |
| | `walk` | aSEQ22_NINJA | walks away into the fog (also: the legs walking in, aSEQ6_LEGS) |
| | `crouch`, `leap` | aSEQ9_NINJA | 4 pictures twice, then 14: down, and up out of the picture |
| | `fall` | aSEQ11_NINJA | 30 pictures: arms spread in the air |
| | `land` | aSEQ12_NINJA | 35: head first, flat on the ground, up, and he beckons |
| | `guard` | aSEQ14 | he comes on, fists ready |
| | `draw` | gSEQ18_ATTACK | the sword from the back, held before the eyes |
| | `slash` | aSEQ19 | the cut (in 1996 only its white arc is drawn) |
| | `raise` | gSEQ20_STAND | the sword raised over the beaten mutant |
| kid | `run`, `afraid` | aSEQ3_CHASE | running for his life, leaning far forward |
| | `held` | aSEQ5_MKID | held up by the collar, kicking |
| | `lie` | gSEQ22_BACK | lying where he fell |
| mutant | `run` | aSEQ4_CHASE | the lumbering chase |
| | `hold` | aSEQ5_MKID | the kid in his right fist at arm's length |
| | `surprise`, `turn` | aANGRY, aSEQ8 | he hears something, turns round |
| | `stance`, `rise`, `roar` | aSEQ13, aSEQ15, aSEQ17 | the fight: he stands, growls, roars |
| | `laugh`, `cut` | aSEQ21_LAUGH, aSEQ21_CUT | he laughs, and the cut goes through him |
| | `dead` | gSEQ22_BACK | what is left |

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
