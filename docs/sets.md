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
| `alley` | gSEQ4_LAYER1, gSEQ5_BACK, gSEQ6_BACK, gSEQ8_BACK, gSEQ9_LAYER1, gSEQ13_BACK, gSEQ22_BACK | 92,000 | the alley and its end wall, the door under the lamp, the fence, the street beyond the pillar, the dead city at its open end, the plank wall of the face-off |
| `wasteland` | gSEQ1_LAYER1..3 | 36,000 | the plain, the city, the rocks, the skull on a pole (the storm: `render/stormsky.ts`) |
| `street` | gSEQ3_LAYER1..3 | 310,000 | the lamp, the tenement and its neon, the overpass, the ruined city |
| `sky` | gSEQ11_MBLURR, gSEQ11_CLOUDS, the fight's grounds | 2,600 | the tube of streaks, the cloud sea, the charged blue |

The places of the demo are these four. The places of [the game](the-game.md) (alleys, East City, rooftops, the
swamp, two chase streets) are a separate kind, *levels*: built by `blender/build_level.py` into `assets/levels/`, open
to walk in from any side, and not tied to any painting.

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
- **The city behind the ninja** (once `tower.py`; since round 13 part of the alley, see Round 13): his low wall, the car park, three rows of tenements with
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

- **The street has two hills.** The bar stands on the top of one; to the left the ground slopes gently away, all of it in
  sight, to a crest 20 m off (the wreck lies on it). Two hollows out of sight hide who runs there: behind the crest, behind the slabs. `ground(x, y)` in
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

## Round 9

- **Street**: `ground()` in `blender/sets/street.py` is a hill; `streetGround` in `shots/city.ts` is the same function and must
  be changed with it. Materials called `lit_*` take the lamps' light, by the share in `LAMPLIT` (`render/sets.ts`); the pools on the
  ground are spot lights, nothing is painted there. The far city leans with the pan by `leanFar()`.
- **Alley**: one set for every scene in it. Only the patrol car (`not_chase_*`) and the near roof (`only_chase_*`) come and go;
  the plank wall behind the close scenes (`face_wall`) is a backdrop of its own.
- **Wasteland**: `great_boulder()` is built from its outline in gSEQ1_LAYER3, in the painting's columns and rows (`crest_at`).

## Round 13

- **No tower set any more.** The tower scene stands in the alley set: `Sets.use('alley', 'tower')` shows the ruins, the sky and the open ground
  (`only_tower_*`) and nothing else (`BACKDROP` in `render/sets.ts`). He stands at the mark `at_tower`, 118 m from the ruins (`tower()` in `sets/alley.py`).
  Same ruins as at the end of the alley, there with the alley's fog on them, here without.
- **Walls that flickered**: walls of different materials shared a plane, and the near plane at 5 cm gave depth steps of 1.7 cm at 118 m.
  `slab()` in `sets/ruined.py` nudges every wide wall by an amount of its own; `Look.near` is 0.4 in the tower, 0.2 at the end of the alley.
- `Sets.fogRuins(false)`: the ruins stand clear over the fog bank (the last scene); the next `use()` puts the fog back.
- `cut_down()`: the end of the building opposite is broken off ragged (`torn`).
- Blood on the walls: `WALL_BLOOD` in `render/effects.ts`, three sheets that follow the walls over their ledges (`line`, measured by rays),
  shapes and reds read off gSEQ22_LAYER1. Move a wall and its `line` has to follow, or the blood is inside it.

## Round 12

- Alley: `street_side()` is the door building's face on the street, `kerb()` the pavement's edge (street at z -0.15), `cut_down()` what stands for the building opposite in the chase and the turn. `SOUTH` is now 3.6.
- `tube(E, pts, r, mat, flare)`: a smooth round pipe through points, its bends rounded; `mouth()` its open end. `pipes()` lays them all.
- `chip(E, at, u, v, s, seed, mats)`: a piece gone from a wall; `column()` and `bite()`: a pier with pieces out of its edges. `missing()` lists those on the door's wall.
- `vent()`: an oval of boards. `door()`: an opening in the wall, not a housing on it (replaces round 11's).
- `Water.drip(at, t)`: a thread, drops and splashes from the mark `pipe_mouth`, rings in the first of `PUDDLES`. Puddles west of x -3.3 reflect the night sky.

## Round 11

- `drain()` in `sets/alley.py`: a real hole in the wall's foot, a round lip (pale over the crown, wall-dark at the feet), seven separate spikes, a dim row behind them.
- `door()`: a deep housing with slanted top corners, a plain leaf, a half-round step. `door_lamp()`: plate, neck, hood tipped out.
- `cracks(E, at, spots, mat, seed)`: jagged cracks with twigs on any wall, `at(u, v)` being its face; `all_cracks()` lists them.
- `wreck(..., kind, wheels, size)` in `sets/ruined.py`: a car's outline (`SEDAN`, `ESTATE`) with windows, wheels, pale edges.
- `Sets.night(k, true)` sinks a place into browns and purples instead of blue (the face-off).

## Round 10

- Alley: one place. It runs along the door's wall (y = BACK); `FENCE` shuts the east end, the tyres are heaped behind it, the street and the ruined city lie west of `WEST`. Shots differ by camera only; the landing and the fog are shot from the fence (`EYE`), the legs from the street by the drainpipe.
- Pieces that would stand in a camera's way: `only_<shot>_...` is there in that shot alone, `not_<shot>_...` in all others. The building opposite (`opposite`) is away in the chase and the turn.
- `Sets.night(k)` darkens the place for one shot; the next `use()` undoes it.
- Puddles: `PUDDLES` in shots/alley.ts, drawn by `render/water.ts` with one mirror for all.
- Lamps on places: the toon shading stops at a lit surface's tone. `Toon.over = 1` lets a lamp go above it, which gives the spotlight its hot spot. It is added after Babylon cuts light times colour off at 1. `Stage.look()` puts it back to 0.
- Wasteland: the skull is traced from gSEQ1_LAYER3 and built in the plane the camera passes it in, its face turned 40 degrees towards us; its light and shade are one picture projected from that side (`SKULL_LIT`).

## The alley, round 16

The patrol car is `cars.bubble` (the round glass car of gSEQ8_BACK). `only_turn_*` holds what only the high camera of
`turn` sees: the navy roof edge before the lens, black behind the fence, the bare street. `ground_shade` is the ground by the door.

### The storm drain and its water (Round 18)

The drain's mouth is at x -2.54 to -1.18 in the foot of the door's wall (z -7.72 in Babylon) and goes 1.35 m in. `GUTTER` in alley.ts gives the
two banks of the stream, pair by pair from the pipe into the drain; move the drain and those points must follow.

### The street side of the alley (Round 19)

`street_side()`: strip, column, front. Everything past the strip is named `not_turn_…`: seen from above the alley the 1996 picture has only the street there.
`street_face(u, v, o)` gives a point on the column or the front behind it. `cut_down()` puts gSEQ4_LAYER2's outlines, in its own pixels, into the room from
the camera of the chase (`CHASE`): move that camera and the building follows.
`swelling()` builds the belt over the vents (`SWELL`, `SWELL_Z`); anything laid on a wall there must add `swell(v, o)` to its distance, or it sinks in.
