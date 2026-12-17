# Sets

A set is a place built in Blender (`blender/sets/<id>.py`) for one or more paintings of 1996:

```sh
tools/build-models.sh sets alley --preview    # renders from every camera mark into $NINJA3D_PREVIEW/sets
```

Out come `assets/sets/<id>.glb` and `<id>.json`: the paintings it stands for, *marks* (named points:
where people stand, `at_*`; where cameras stand and look, `cam_*`, `look_*`), its lamps, and its triangle
count. Marks are written in Babylon's coordinates (Blender `(x, y, z)` is `(x, z, -y)`), so a shot reads
them as they are: `c.sets.mark('alley', 'cam_chase')`.

The geometry kit is CORE 3D's environment kit (`core3d.env.Env`, `masonry`, `surface`): boxes, cylinders,
tori, prisms, boulders, tyres and cables with box-mapped UVs, and procedural materials for render,
masonry, slabs, planks, painted metal and far-off windows, baked to textures. `blender/sets/kit.py` holds
what the sets share: the blue night materials, barrels, crates, stacks of tyres, round vents, sewer
gratings, drainpipes, and `cityscape()`, rows of dark blocks with a few lit windows for every horizon.

| Set | Paintings | Triangles | Built |
|---|---|---|---|
| `alley` | gSEQ4_LAYER1, gSEQ5_BACK, gSEQ6_BACK, gSEQ8_BACK, gSEQ9_LAYER1, gSEQ13_BACK, gSEQ22_BACK | 11,700 | the alley and its end wall, the door under the lamp, the fence, the street beyond the pillar |
| `wasteland` | gSEQ1_LAYER3 | 16,500 | the ridge of rock he stands on, stones, the skull on a pole, the plain |
| `street` | gSEQ3_LAYER1, gSEQ3_LAYER2 | 15,500 | the tenement with fire escapes and the washing line, the WILDHOUSE neon, lamps, the street, a car |
| `tower` | gSEQ7_BACK, gSEQ7_NINJA | 5,400 | the roof with parapet, water tank, vents, antenna, and the city 60 m below |

## Seven paintings, one alley

The chase ends at a door under a lamp. So does the shot of the kid caught, the legs walking in, the view
from above, the fence where the mutant laughs, and what is left at the end. Put next to each other the
paintings are one place, painted from seven cameras: the same door in a recess, the same yellow cone of
light from the lamp over it, the same two round vents with slats, the sewer grating at the foot of the
wall, the red-brown fence to the right with barrels, tyres and crates against it.

![The paintings of 1996 above, the alley from the same cameras below](images/alley.jpg)

So the alley is built once. Its end wall is at y = 8 m, the door 1.4 m wide in a recess of 0.7 m, the lamp
2.5 m up with a warm point light under it (the only warm light in the alley, as in the paintings); the
walls are 5 m to each side; the alley runs 34 m to where it opens on the ruined city. Each painting's
camera is a mark: where the painter must have stood to see what he painted, found by putting the camera
there and comparing the preview render with the painting.

## What stays painted

Skies, distant cities, fog banks, clouds: the paintings of 1996 are decoded at run time
(`render/pictures.ts` reads `NINJA2.000`, palette and all) and hung on curved backdrops
(`Effects.backdrop`): a band of a cylinder round the camera, unlit, colour 0 transparent. The intro's storm
sky and sea with the far city, the street's skyline, the ruined city beyond the alley's end, the clouds of
the fall, the fog drifting across the alley's end. They were painted to be far away and look right there;
modelled again they would have looked worse and cost more.

## Lights

The sets carry their lamps as marks; the [shots](shots.md) light them. Materials named `unlit_` (lamp
glass, lit windows, the neon) glow by themselves. No environment map: at night the only highlights are
the lamps', and a dull `specularIntensity` keeps old render from looking wet.
