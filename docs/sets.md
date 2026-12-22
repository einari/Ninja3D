# Sets

A set is a place built in Blender (`blender/sets/<id>.py`) for one or more paintings of 1996:

```sh
tools/build-models.sh sets alley --preview    # renders from every camera mark into $NINJA3D_PREVIEW/sets
```

Out come `assets/sets/<id>.glb` and `<id>.json`: the paintings it stands for, *marks* (named points:
where people stand, `at_*`; where cameras stand and look, `cam_*`, `look_*`), its lamps, and its triangle
count. Marks are written in Babylon's coordinates (Blender `(x, y, z)` is `(x, z, -y)`), so a shot reads
them as they are: `c.sets.mark('alley', 'cam_chase')`.

The geometry kit is CORE 3D's environment kit (`core3d.env.Env`, `masonry`): boxes, cylinders, tori,
prisms, boulders, tyres and cables with box-mapped UVs. The materials are painted and flat
(`sets/toonkit.py`, see [the look](the-look.md)). `blender/sets/kit.py` holds
what the sets share: the blue night materials, barrels, crates, stacks of tyres, round vents, sewer
gratings, drainpipes, and `cityscape()`, rows of dark blocks with a few lit windows for every horizon.

| Set | Paintings | Triangles | Built |
|---|---|---|---|
| `alley` | gSEQ4_LAYER1, gSEQ5_BACK, gSEQ6_BACK, gSEQ8_BACK, gSEQ9_LAYER1, gSEQ13_BACK, gSEQ22_BACK | 23,500 | the alley and its end wall, the door under the lamp, the fence, the street beyond the pillar, the dead city at its open end, the plank wall of the face-off |
| `wasteland` | gSEQ1_LAYER1..3 | 18,000 | the plain, the city, the rocks, the skull on a pole (the storm: `render/stormsky.ts`) |
| `street` | gSEQ3_LAYER1..3 | 290,000 | the lamp, the tenement and its neon, the overpass, the ruined city |
| `tower` | gSEQ7_BACK, gSEQ7_NINJA | 16,300 | the open ground, the dead city to its roofs, the spires behind |
| `sky` | gSEQ11_MBLURR, gSEQ11_CLOUDS, the fight's grounds | 32,500 | the tube of streaks, the cloud sea, the charged blue |

## Seven paintings, one alley

The chase ends at a door under a lamp. So does the shot of the kid caught, the legs walking in, the view
from above, the fence where the mutant laughs, and what is left at the end. Put next to each other the
paintings are one place, painted from seven cameras: the same door in a recess, the same yellow cone of
light from the lamp over it, the same two round vents with slats, the sewer grating at the foot of the
wall, the red-brown fence to the right with barrels, tyres and crates against it.

![The alley in six scenes: 1996 left, 3D right](images/alley.jpg)

So the alley is built once. Its end wall is at y = 8 m, the door 1.4 m wide in a recess of 0.7 m, the lamp
2.5 m up with a warm point light under it (the only warm light in the alley, as in the paintings); the
walls are 5 m to each side; the alley runs 34 m to where it opens on the ruined city. Each painting's
camera is a mark: where the painter must have stood to see what he painted, found by putting the camera
there and comparing the preview render with the painting.

## Everything modelled

Since the second version nothing is a painting hung behind the world. What the paintings of 1996 have far
away is modelled at its real size and distance, in flat paint ([the look](the-look.md)):

- **The intro** (`wasteland.py`, `render/stormsky.ts`): the storm is weather, not a model: a deck of cloud
  300 to 1,100 m up, ray marched through a volume of noise (billows and curls), lit by the moon above it
  through the cloud. Where gSEQ1_LAYER1 has its four breaks the deck opens, and the moonlight falls through
  into the rain under it in slanting shafts (the same march, towards the light, at every step). It drifts,
  and the lightning lights it from inside. The plain runs flat to the
  horizon; the city is 95 towers on a rise 1.9 km away, spires and two needles, a few windows lit; roads run
  from it. The skull on its pole and the rocks are where the near layer has them.
- **The street** (`street.py`): the lamp at the corner with its signs and floodlight, the tenement with
  its rounded corner, the bar's lift door (a heavy frame with rounded shoulders, two sliding leaves that meet
  at a seam, a barred window low at the seam, the indicator box over it) and the neon Wildhorse as glass tubes
  in three lengths (W-i-l, d-h-o, r-s-e: `unlit_neon_a/b/c`, the frame and the door's strip), fire
  escapes and the washing line; the overpass on its pillar with round lamps and hanging cables; the ruined
  city in the fog with shafts of light.
- **The alley's open end** (`alley.py`): two pillars on plinths, ruins paler with distance, a rolling bank
  of fog; the lamp's cone of light over the door.
- **The city behind the ninja** (`tower.py`): his low wall, the car park, three rows of tenements with
  their windows in grids, gantries in the haze.
- **The sky** (`sky.py`): the leap's tube of streaks (the 1996 motion blur picture, painted procedurally
  and scrolled), the cloud sea under a moonbeam, and the charged blue round the fight's close-ups.

## Lights

The sets carry their lamps as marks; the [shots](shots.md) light them. Materials named `unlit_` (lamp
glass, lit windows, the neon) glow by themselves. No environment map: at night the only highlights are
the lamps', and a dull `specularIntensity` keeps old render from looking wet.

## Fourth pass: the paintings' own colours and distances

- **Wasteland**: he stands on a ridge 110 m above the plain (`DROP`). From 1.4 m a flat plain lies in the line
  of the horizon; the painting sees it from above, roads fanning out and the city's own ground showing. The
  camera's far plane is 30 km there (`Look.near`, `Look.far`). Plain, roads and towers are unlit in the
  painting's navy.
- **Street**: the far city is a low skyline of works and chimneys 170 to 330 m off with a mountain of lit
  cloud over it (spheres, `plume`), not towers at 40 m; the sky one flat navy; fog 0.0016. The lamp's pool is
  wide. The wall round the sign is unlit and dims with the neon.
- **Neon**: besides the bad length, the whole sign drops to gSEQ3_NEON1 (tubes dull red, wall dim) for a
  moment every six seconds: 1996 has exactly those two pictures of it.
- **Alley**: walls, ground, dressed stone and fence in the colours counted in gSEQ4/6/8/9.

## Sixth pass

- **The street has two hills.** The bar stands on the top of one; to the left and beyond, the ground falls
  six metres into a hollow with a second, lower hill 20 m off (the wreck lies on it). `ground(x, y)` in
  `blender/sets/street.py` and `streetGround` in `shots/city.ts` are the same function: the set is built on it
  and the kid and the mutant run on it, so the near hill hides them in the hollow and they come up over its
  edge head first, as aSEQ3_CHASE draws it. Nothing else hides them.
- **The alley's door lamp is a real spot light** (`Stage.spot`): full inside a 43 degree cone, falling off
  softly to nothing at 86, so the pool on the ground has no rim. The cone of light in the air is its own small
  shader (`render/sets.ts`): brightest where one looks through the most of it, nothing at its outline,
  thinning towards the ground. (A material from a glTF file is marked opaque and ignores its alpha: that is
  why the cone was a solid yellow hat before.)

## Cars

`blender/sets/cars.py`: `cars.car(E, at, yaw, kind, paint=..., wreck=...)`. Three kinds (`saloon`, `patrol`,
`van`), each a skin over stations along its length (half width, bottom, top), so it has a bonnet, a boot and
shoulders; on it a raked glasshouse, a roof, pillars, bumpers, lamps, wheel arches, and tyres with hubs. A
`wreck` sits down on its rims, has a wheel gone and the bonnet up. Each set gives it its own materials (the
names are parameters). The car park under the tower has all three in three paints; the street has a wrecked
saloon on the far hill; the street by the alley a wrecked patrol car.

## Ninth pass

- **Wasteland**: the sky is the painting's own (`StormSky.painted`, the azimuth of LAYER1's left edge, so it
  scrolls as LAYER1 does); plain/city colours through paint.py; skull in profile; rocks along the bottom only.
- **Street**: where things stand follows from how the three layers scroll during the crane down (house 315
  rows, bridge 256, far city 94): bridge 13.4 m off; the far city is not tilted to but turned under the camera
  (`Sets.tiltFar`). The bar's wall is flat and dark with the lamp's dome painted on in three lilacs
  (`wall_lit_a/b/c`), lamps add to it. Camera far plane 8000 in the street (the sky dome is 3000 m).
- **Alley**: door open with its leaf, crate, barrel, pool of yellow.

## Round 6: places keep their paint

- `Toon.hue` (0.35): how much of the light's own colour goes on a place's surfaces; the rest of the light counts
  as white. A dark blue-grey wall under a blue moon lost all its red and showed teal.
- `toonkit.mottle` never leaves the range between its `dark` and `light` tone.
- A ground with hills is ONE mesh with shared corners, smooth shaded (street road): separate quads shade as a
  chequerboard.
- What shows as "sky" in the street is the fog's colour (the dome is beyond the fog): change `fogColor`.
- Alley pieces per painting: `only_chase_front/roof/ledge`, `only_legs_buttress` (legs and stand),
  `only_stand_wall`, `not_chase_wall`, `not_chase_not_stand_pillar`. `Sets.use(id, ...only)` reads every
  `not_<shot>` in a name.
- Tower: one open ground at the height he stands on; the shot's camera looks down at his feet and up at his
  head (city.ts `down`).
- End of the alley: key `[0.3, -0.22, -0.92]` (from beyond the pillars, low), sky `#161f5a`.
- `Effects.splats([[x, y, z, yaw, w, h], ...])`: blood on walls, drawn into a small texture.

## Round 8

- **One dead city** (`sets/ruined.py`): gSEQ7_BACK, gSEQ9_LAYER1 and gSEQ22_BACK show the same buildings, so they are built
  once, placed in the pixels of the painting, in two counted palettes (`ALLEY` in the fog, `TOWER` clearer). This replaces
  the older boxes, car park and rows of tenements described above. The scene's fog does not touch it (`render/sets.ts`).
- **The tower's camera** tilts by 1996's own scroll of the backdrop: the kerb is row 576 of gSEQ7_BACK, and the shot puts
  it where the screen of 1996 has it.
- **The alley**: a door frame with cut corners, oval vents with loose slats, ledges, a grating of bent bars, broad fence
  planks with tyres heaped behind, the dead motor and open cartons; the wall the kid runs past has its pier, slot and pipe.
- **The face-off, the laugh and the cut** stand at `at_face`, 60 m to the side, before the planks of gSEQ13_BACK.
- **The clouds he rises before** (`StormSky.crown`): gSEQ11_CLOUDS as a mountain of cloud with rays from its peak.
