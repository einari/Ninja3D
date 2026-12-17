# Logos

The title cards of 1996 are pictures: the MELON & SCOOP card, the line "THE YEAR IS 2035 A.D.", the red
NINJA with its 2 painted on stroke by stroke, and the credits: a white NINJA over a grey 2, and eight pages
of text. In 3D all of it is lettering again, sharp at any size:

```sh
uv run --with potracer --with pillow --with numpy python tools/trace/trace.py   # assets/vector/*.svg, *.json
tools/build-models.sh logos --preview                                            # assets/logos/<id>.glb
```

![The logos](images/logos.jpg)

## Two kinds of letters

**Typed text is set in a font.** Most of the text of 1996 was typed in a paint program, in a font. Each is
matched with a font on the machine that has the same shapes, and set again with Blender's text objects
(`text()` in `blender/build_logo.py`):

| Text | 1996 | Font |
|---|---|---|
| SCOOP, PRODUCTION 1995/96, mel on | a round bold sans | Arial Rounded Bold |
| THE YEAR IS 2035A.D. | a rough hand-lettered face | Papyrus |
| the credits' pages | a serif | Times New Roman |
| Thanks to everybody at Funcom! | a typewriter | Andale Mono |
| the yin-yang and the infinity signs | | Arial Unicode |

**Drawn lettering is traced.** The NINJA of the logo and of the credits are Melon's drawings, not a font.
`tools/trace/trace.py` masks their colour, upsamples the mask eight times with a bicubic filter, blurs it a
little so the edge follows the drawn curve and not the pixel steps, and traces it with potrace into Bezier
curves (`assets/vector/ninja.svg`, open it in any editor). The 2 of the logo is painted on in seven strokes
(aSEQ2_LOGO); each stroke is traced, so the 3D 2 grows as the 1996 one does. The last stroke, whole, is also
the grey 2 behind the credits' NINJA, which in 1996 is mostly hidden behind the letters and can't be traced
there.

## The layout is Melon's

Every piece is fitted to the box its ink has in the picture of 1996 (`fit()`): the box is measured once in
pixels (`CREDITS` in `build_logo.py` lists every line of every page with its box), and the text is scaled
to it with its own proportions kept to within 12 to 60 percent. So the 3D card has its lines where the 1996
card has them, at the same size, but in real letters.

Pieces are extruded and bevelled: the logo's NINJA 6 pixels deep with a 0.9 pixel bevel, the title text a
little, the credits' text not at all (flat, unlit white, fading as the palette colour does). The glTF holds
one node per part: `logo`, and for the credits `page1` .. `page8`.

## On screen

- **The title cards** turn slowly towards the camera out of the dark while a light sweeps over their
  letters; their brightness is the palette fade of 1996.
- **The NINJA logo** flies away. In 1996 `BitmapZoom` shrinks it from 7,600 pixels wide to 54; in 3D its
  distance is set so its width on screen is the zoomed width, frame by frame. When the eight shine pictures
  run, `Logo.only('two', n)` shows stroke n of the 2. Motion blur trails it as `MotionBlurr` did.
- **The credits**: the logo where the card has it, turning a little; the page the demo shows; its text
  fades with the colour the demo fades (`SetCol(4, n, n, n)`).

## Traps

- potracer (the pure Python potrace) treats dark as ink: pass the inverted mask.
- Blender's font curves at default resolution make a million triangles for eight pages of text. Resolution
  3 and no bevel for small flat text; resolution 6 for the logos.
- Picking fonts by eye at 320 pixels is easy to get wrong: Trattatello looked right in a list and wrong on
  the card. Compare on the card.

## Where

- `tools/trace/trace.py`, `assets/vector/` (traced outlines)
- `blender/build_logo.py` (fonts, boxes, extrusion), `blender/out/logo_*.blend`
- `apps/web/src/render/logos.ts`, `shots/opening.ts`, `shots/credits.ts`
