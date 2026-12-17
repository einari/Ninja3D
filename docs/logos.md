# Logos

The title cards of 1996 are pictures: the MELON & SCOOP card, the line "IN THE YEAR 2035...", the red
NINJA 2 that zooms in from far too big, and the credits' NINJA. In 3D they are the same pictures, made
solid:

```sh
tools/build-models.sh logos --preview      # assets/logos/<id>.glb, previews in $NINJA3D_PREVIEW/logos
```

![The four logos, extruded from their pictures](images/logos.jpg)

## From a picture to a solid

`blender/build_logo.py`, for each logo:

1. **The mask.** Every pixel that is not colour 0, from `raw/pictures/<file>.png`.
2. **The distance.** A signed distance to the mask's edge in pixels: erosion counts how deep inside,
   dilation how far outside, then a few passes of smoothing take out the city-block steps. Thin pixel text
   (1-pixel strokes in the MELON card) is upsampled 2 or 3 times first, or its strokes melt away.
3. **The field.** On a voxel grid half a pixel fine, the 2D distance is looked up bilinearly (no staircase)
   and combined with the depth into a rounded slab: `length(max(a, b, 0)) + min(max(a, b), 0) - edge`,
   where `a` is the 2D distance plus the edge radius and `b` the distance from the front and back faces.
4. **The mesh.** OpenVDB meshes the field; `lowpoly` brings it to 30,000 triangles.
5. **The colour.** UVs are projected from the front: every vertex gets the picture's pixel in front of it.
   The colour image is the picture, brightened, with its colours grown outwards over the transparent pixels,
   so the rounded edges and the sides take the colour of the outline they are next to.

The result has exactly the letters Melon painted, with their bevels and highlights, at any size, from any
side.

| Logo | Picture | Size | Depth |
|---|---|---|---|
| `ninja` | gSEQ2_LOGO | 4.0 × 1.44 m | 0.42 m |
| `melonscoop` | gMELONSCOOP | 4.0 × 2.98 m | 0.10 m |
| `year2035` | g2035 | 4.0 × 0.43 m | 0.08 m |
| `credits` | gCREDITSLOGO | 4.0 × 2.12 m | 0.24 m |

## On screen

- **The title cards** turn slowly towards the camera out of the dark while a light sweeps over their
  letters; their brightness is the palette fade of 1996 (130 retraces up, a hold, 130 down).
- **The NINJA logo** flies away. In 1996 `BitmapZoom` shrinks it from 7,600 pixels wide to 54; in 3D its
  distance is set so that its width on screen is the zoomed width, frame by frame: `dist = 2 / ((w/320) *
  tan(fov/2) * aspect)`. When the eight shine pictures of aSEQ2_LOGO run over it, a point light passes
  over the 3D letters.
- **The credits logo** hangs over the eight pages of text, which are the pictures of 1996 on a card under
  it, faded in and out with the colour the demo fades (`SetCol(4, n, n, n)`).
