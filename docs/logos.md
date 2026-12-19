# Logos

The title cards of 1996 are pictures: the MELON & SCOOP card, the line "THE YEAR IS 2035 A.D.", the red
NINJA with its 2 painted on in one brush stroke, and the credits: a white NINJA over a grey 2, and eight
pages of text. In 3D all of it is lettering again, modelled after what each piece *was* in 1996, sharp at
any size:

```sh
uv run --with scikit-image --with shapely --with pillow python tools/trace/strokes.py              # pixel fonts
uv run --with potracer --with pillow --with numpy --with scikit-image python tools/trace/trace.py   # drawn lettering
tools/build-models.sh logos --preview                                                               # assets/logos/<id>.glb
```

![The logos](images/logos.jpg)

## Three kinds of letters

**Pixel fonts are pen strokes.** The melon. logo, SCOOP, PRODUCTION 1995/96, the A and the &, and the line
under the credits' logo were typed in a paint program in small pixel fonts, every stroke one pixel wide (two
for SCOOP; the credits' melon four). Traced as filled shapes they turn into blobs, and no font on a
computer of today has their shapes. `tools/trace/strokes.py` reads them as the pen strokes they are:

1. the centre line of each stroke: the pixel centres, or the skeleton of a wider stroke (with its little
   spurs cut off),
2. followed into chains, from end to end; junctions and square corners (two straight runs at a right
   angle, as in the n of melon) are pinned,
3. smoothed: a stair of diagonal pixels becomes the curve it stands for (the arches of the m), a skeleton's
   half-pixel wobble is relaxed away,
4. drawn again with a pen of the stroke's width (shapely), round joins, square ends.

The melon. logo is a plate of two halves, light and dark, with the letters cut through it in the other
half's colour (the l's foot crosses into the dark half and changes colour there). In 3D the plate is two
slabs with letter-shaped holes, and the letters are set into the holes a little deeper, in the other colour.

**Drawn lettering is traced and faired.** NINJA, the 2 and THE YEAR IS 2035A.D. were drawn. `fair()` in
`tools/trace/trace.py` does what CORE 3D did for the DiMaga plate: the coverage is enlarged smoothly, the
line through its middle followed with marching squares, every point where it turns more than 65° within a
pixel pinned as a corner (the tips of the serifs, the joints of the N), and the rest smoothed along the line
by about a pixel and a half, which takes out the stairs of the pixels and keeps the curves of the brush.
The NINJA exists twice in 1996, in the logo and in the credits, at the same size but rendered apart: both
are read, and the line runs between them.

**Typed serif text is set in a font.** The credits' pages are Times New Roman, each line fitted to the box
its ink has in the picture of 1996 (`CREDITS` in `blender/build_logo.py`).

## The 2 is one brush stroke

In 1996 the 2 is painted on in seven pictures (aSEQ2_LOGO): the top bar from the left, the curl, the
diagonal, the foot. The 3D 2 is one model, and each point on it knows how far along the stroke it is:
`two_order()` in `trace.py` takes the picture each pixel first appears in, and within that picture the
distance through the paint from where the last one ended (`assets/vector/two_order.png`). Blender writes it
into the 2's UV (`reveal_uv`), and the shot shows what is below a limit (`Logo.reveal`, a material plugin
that discards the rest). The limit runs on between the pictures, so the stroke grows smoothly.

## Light

The lettering is not cel shaded and has no ink: letters have to read. Its material (`EnamelPlugin` in
`render/logos.ts`) measures the light like the toon does, relative to a fully lit surface in the shot, so a
letter facing the light has its colour of 1996 whatever the shot's look, the bevels turning away darker,
with a sheen on top.

## On screen

- **The title cards** turn slowly towards the camera out of the dark while a light sweeps over their
  letters; their brightness is the palette fade of 1996.
- **The NINJA logo** flies away. In 1996 `BitmapZoom` shrinks it from 7,600 pixels wide to 54; in 3D its
  distance is set so its width on screen is the zoomed width, frame by frame. When the shine pictures run,
  the 2 is painted on behind the letters. Motion blur trails it as `MotionBlurr` did.
- **The credits**: the logo where the card has it, turning a little; the page the demo shows; its text
  fades with the colour the demo fades (`SetCol(4, n, n, n)`).

## Traps

- Blender's curves at default resolution make hundreds of thousands of triangles of a dense outline: the
  faired outlines are poly splines (one point per point), and the strokes are simplified to 0.04 pixels.
- A curve's bevel grows the shape: `offset = -bevel` keeps its outer edge on the line of 1996.
- potracer (the pure Python potrace) treats dark as ink: pass the inverted mask.

## Where

- `tools/trace/strokes.py`, `tools/trace/trace.py`, `assets/vector/` (outlines and the 2's order)
- `blender/build_logo.py`, `blender/out/logo_*.blend`
- `apps/web/src/render/logos.ts`, `shots/opening.ts`, `shots/credits.ts`
