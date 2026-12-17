# Shots

## The director

`apps/web/src/director.ts` runs every frame of the browser:

1. The runner advances the demo of 1996 to the music's time. The frame on its monitor is `m.shown`.
2. The director finds the shot for `m.shown.scene`. At a cut (a new scene) it switches all sets, actors,
   logos and effects off and calls the shot's `enter`.
3. The palette fade of the colour banks the frame draws with sets the stage's brightness, or its flash to
   white (below).
4. The shot's `update(ctx)` sets the set, the look, the camera and the actors.
5. The stage renders.

A shot is an object with the scene names it shows and an `update`:

```ts
const caught: Shot = {
  scenes: ['caught'],
  update(c) {
    alley(c, { keyPower: 1.2 });                           // the set and its night
    camera(c, 'caught', 0.9, V(-0.6, 0, 0.6));             // the painting's camera mark
    const s = animShare(c.m, c.frac);                      // aSEQ5_MKID: 6 pictures in a loop
    c.mutant.show().place(0.9, 0, -4.9, Math.PI * 0.8).pose('hold', s, c.dt);
    c.kid.show().pose('held', s, c.dt);
    hang(c);                                               // the kid under the mutant's fist
  },
};
```

`ctx` holds the stage, the three actors, the sets, the logos, the effects, the machine of 1996, the frame
it shows, the fraction of the next tick, seconds since the last picture, and ticks since the scene began.
Shots keep no state of their own, so seeking anywhere is exact.

| File | Scenes |
|---|---|
| `shots/opening.ts` | `melon`, `2035`, `intro`, `logo` |
| `shots/city.ts` | `city`, `city-chase`, `tower`, `air` |
| `shots/alley.ts` | `chase`, `caught`, `legs`, `stand`, `surprise`, `turn`, `jump`, `landing`, the fight, `laugh`, `cut`, `head`, `fog` |
| `shots/credits.ts` | `Credits` |
| `shots/painting.ts` | a fallback: the pictures of the frame on cards (for a scene that has no 3D shot) |

## Cameras

Most cameras are a set's marks: the painter's camera, sometimes nudged closer (`camera(c, 'end', 0.9,
offset)`). Some follow the demo's numbers:

- **intro**: fitted to the three layers of 1996 to within two pixels: the camera pans with the far layer's
  scroll (the clouds and the city are 2 km away, so only turning moves them) and trucks 7 mm per pixel of
  the near layer's along a line 5.2 m in front of the ninja; field of view 0.48 rad from his size on screen.
  The fit was a brute-force search over truck rate, distance, start and field of view against where he and
  the skull cross the screen in a dozen frames.
- **city**: cranes from the roofs (`cam_top`) to the street (`cam_street`) as the near layer scrolls from row
  29 to 344.
- **city-chase**: still; the kid and the mutant follow paths read off the sprites' positions in the 45
  pictures of aSEQ3_CHASE (`follow()` in `shots/city.ts`).
- **tower**: rises with the row at the centre of the 800-row picture, from his shins to his head.
- **logo**: the logo moves, not the camera, to match `BitmapZoom`'s width.
- **close-ups** of the mutant: `faceCam()` reads his head bone and stands in front of his face, at a distance
  and an angle round from straight on, as the drawn close-ups do (aANGRY in profile, aSEQ15 and aSEQ17 head
  on).
- **landing**: the 14-step shake table of 1996 moves the whole picture by up to 10 rows; here it moves the
  camera by 12 mm a row.

## Light and look

`render/stage.ts` makes the lights every shot shares: a key (directional, with soft shadows), a rim from
behind, a hemispheric ambient, and one point lamp a shot may put anywhere (the door lamp, the neon, the
sweep over a logo). Shots never make lights of their own; they set them with `stage.look({...})`: sky and
fog colour and density, key direction, colour and strength, rim, ambient, bloom, exposure, contrast,
vignette, grain. ACES tone mapping, FXAA, bloom, grain and a glow layer for the emissive eyes and lamps.

The nights are blue, as painted: the alley's key is a cold `#7a8cff` from above and in front, the door lamp
`#ffc84a` the only warm light; the fight's close-ups go to the saturated blue of their drawn backgrounds
(`#0b1a6a` sky, `#5a7aff` key); the street adds the neon's pink as a rim.

## Fades and flashes

The demo fades by changing the palette: each bank of 64 colours has a fade from −64 (black) through 0
(normal) to +63 (white). The director takes the fades of the banks the frame actually draws with, the
brightest of them, and sets `stage.brightness` (below 0) or `stage.flash` (above 0); the stage puts a black
or white cover over the picture. So every fade to black between scenes, the flash to white after the
slash, and the flash out of the light at the end of the fight are the demo's own.

Two things went wrong with this first and are worth knowing:

- The fade must be read live from the machine, not from the frame: the opening cards fade over 260
  retraces without drawing a new frame, and the frame's copy of the palette is from before the fade began.
- Not bank 0: the fight's close-ups unpack to bank 192 and leave bank 0 black. Reading bank 0 made them
  black.

Lightning in the intro is a palette flash too. There it is not turned into white over the picture but into
light: the key, the rim, the ambient and the painted sky all brighten with it.

## Effects

`render/effects.ts`, all switched off at every cut:

- **Motion blur**: Babylon's object-based motion blur, its strength set by the shot (`look({ blur })`):
  runners, the flying logo, the leap. In 1996 `MotionBlurr` averaged the screen with the last one.
- **Streaks**: the leap and the drawn sword rush past the modelled tube of streaks, scrolled by the row
  gSEQ11_MBLURR is drawn from.
- **Speed lines** in the leap, rushing down past him.
- **The cut**: see below.
- **The slash**: aSEQ19 draws only a white arc. In 3D a crescent of light sweeps through the cut and fades.
- **Blood**: a particle system at the mutant's chest when he is cut, at his neck in the head shot.

## The cut and the head

aSEQ21_CUT draws a thin red line across the mutant, from his left arm over the chest to his right arm, over
eight pictures; then blood bursts along it and the arms drop. In 3D the line is a tube along half an ellipse
in a tilted plane through his chest (`Effects.cutLine`), revealed with the pictures. At the burst a second
instance of the mutant (`mutantTop`) is shown: the first keeps what is below the plane, the second what is
above, by clip planes set per mesh while it draws (`Actor.slice`); the top half slides forward and down.

The head (gSEQ21_HEAD) is the same trick with five planes: one at the neck, four round the head so the
shoulders and the collar stay behind. It drifts through the dark blue, blood running from the neck.
