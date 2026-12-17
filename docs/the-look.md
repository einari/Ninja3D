# The look

The first version of Ninja 3D was lit and textured like a modern game: soft physically based shading, CORE
3D's photographic materials (grime, stains, masonry), the paintings of 1996 hung behind it all as
backdrops. Next to the demo it looked wrong in every frame. The drawings of 1996 are cartoons: flat colour
in two or three tones, dark outlines, airbrushed backgrounds. The second version is cel-shaded with ink
lines, and everything in it is modelled.

## Cel shading

`apps/web/src/render/toon.ts`. Every material is a Babylon `StandardMaterial` with a small plugin
(`MaterialPluginBase`) that rewrites one line of the fragment shader: right after the loop over the lights,
the light a pixel got is snapped into three bands (shadow, mid, lit) with soft edges two hundredths wide,
keeping its hue. A highlight is a hard spot or nothing.

```ts
float q = dark + (mid - dark) * smoothstep(e1 - w, e1 + w, L) + (lit - mid) * smoothstep(e2 - w, e2 + w, L);
diffuseBase = hue * q;
```

The band edges are shares of `Toon.ref`, the light a fully lit surface gets in this shot, which the stage
computes from the key and the ambient in `stage.look()`. So a darker night keeps its three tones instead of
collapsing to one.

The glTF files still carry PBR materials (that is what Blender exports); `toonMeshes()` swaps each for its
cel twin when a set, a character or a logo is loaded. Names say what is special: `unlit_` glows by itself,
`shaft` is light added to what is behind it, `cloud`, `fog` and `ruin_far` show their own colours a little
even in shadow (`glow`) and are not fogged twice.

## Ink

The outlines are Babylon's outline renderer on the characters and logos: the mesh drawn again, grown along
its normals, in near-black, behind the real one. The width is a share of the character's height (1.1 cm on
the 2 m ninja). The sets have no ink: the backgrounds of 1996 have none.

## Painted materials

`blender/sets/toonkit.py`. A painted material is a base colour picked from the painting with the colour
picker, a darker and a lighter tone, and a low-contrast mottle of smooth noise at brush scale, posterized
to three or four tones as the 1996 palette is, with vertical streaks where rain ran down render. Stone is
`blocks()`: flat tones per block, dark mortar, a lighter top edge. The sets' kit (`sets/kit.py`) uses these
since the second version; its old photographic materials are still there as `materials_photo`.

Skies are gradient domes. Clouds are metaballs meshed by Blender, painted by direction from the camera
(`sky_uv()`: u along the azimuth, v up the elevation), so a swirl or a break in the clouds lands where the
painting has it, whatever the shape of the blob it falls on.

## Lettering

Text is set in fonts, and drawn lettering is traced: see [logos](logos.md). Nothing in the second version is
pixels made solid.

## Traps

- The cel bands need a reference light. Without `Toon.ref` a dim shot was all shadow tone and a bright one
  all lit tone: flat in both cases.
- The glow layer makes everything emissive shine. Clouds and fog are given their colour as emission so
  they read in shadow; they must not glow (`metadata.noGlow`), or the whole sky blooms.
- Babylon's outline is a second draw of the mesh: an open mesh (the hood, a ribbon) gets ink on both sides.

## Where

- `apps/web/src/render/toon.ts` (plugin, `toonMeshes`, `ink`), `stage.ts` (`Toon.ref`, glow selector)
- `blender/sets/toonkit.py` (painted materials, skies, clouds, windows)
