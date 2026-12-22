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

`apps/web/src/render/ink.ts`. The lines are drawn on the picture from the depth and the normals of what is
in it: one even line whatever the distance, round every shape and along its creases. In 1996 a line is one
pixel of 200 rows and it is not black: it is a darker tone of the colour it borders (dark olive round the
mutant's arm, a darker navy round the ninja). So the line here is 0.85 px either side at 600 rows (it was
2.4, and read as a felt pen), and its colour is a third of the colour under it, a little towards black.
`Look.inkFar` is the distance beyond which nothing is inked (40 m; 16 m when the ninja walks into the fog).

## The people are cels

A sprite of 1996 has the same colours on every background: it is not lit by the place. The first cel shading
took its hue from the lights, so the navy ninja went purple under the alley's lamp and the characters had to
be painted brighter than drawn to survive the night. Now the cast's materials are cels (`ToonOptions.cel`):
the lights only decide which tone a spot gets; the tones are the character's own albedo (lit and main tone)
and 0.36 of it in linear light (the shadow, about 0.6 on the screen, as 1996 paints it). The albedos are the
colours read from the pictures (`C` in `blender/characters/*.py`).

Where 1996 draws the ninja purple-black instead of navy (against the storm, on the tower, in the close-ups
of the fight) the shot gives the cast a colour cast: `Look.cast` multiplies and `Look.castAdd` adds, both in
linear light (`PURPLE` in `shots/shot.ts`). Values were found by measuring the screen, because the tone
mapping has a toe: a small linear value is black on the screen.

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
- An emissive eyeball glows whole in the glow layer: the ninja's face was a brown ball until the eyes' whites
  were made black, so that only the red of the iris shines.
- A colour cast written as it looks on the screen is wrong in the shader: it works in linear light.
- Eyes shine but are kept out of the glow layer (`noGlow`): its halo made a pale ball of the ninja's face.

- **8 bits of linear light are not enough for a night.** A post process is made with an 8 bit target unless it is told
  otherwise, and the picture is still linear there: everything under about 18 of 255 on the screen has two steps, and each
  channel falls to 0 or jumps to 18 on its own. Dark greys turned into teal and maroon patches with hard edges (rounds 6
  to 15 repainted walls because of it). Give every pass before the image processing `TEXTURETYPE_HALF_FLOAT`.

## Where

- `apps/web/src/render/toon.ts` (plugin, `toonMeshes`, `ink`), `stage.ts` (`Toon.ref`, glow selector)
- `blender/sets/toonkit.py` (painted materials, skies, clouds, windows)

## Neon

The tubes of the Wildhorse sign are unlit materials, which the glow layer leaves out (the paintings on cards
are unlit too and must stay sharp), so the sign had no halo. Materials named `…neon_a/b/c` now glow at half
strength, the frame and the door's strip at an eighth: at full strength the board turned to pink milk. The
flicker never ran before: the loader names an unlit material `unlit_<name>`, the shot looked for
`unlit_neon_b` and the material is `unlit_unlit_neon_b`. `neonFlicker` (shots/city.ts): the middle length
drops out every 2.6 s, sits dark with an ember, and strikes again in a stutter of 1/25 s flashes that get
surer; the last length sags and blinks; the others dip with it.

## The storm clouds without the dots

Three things drew the pattern of the ray jitter into the sky:
- the density was remapped over the coverage, which goes to zero at a break: a cliff, leaving grains of full
  cloud a few metres across. It is divided by at least 0.3 now, with a soft onset;
- the cloud was denser than a step is long: its lit skin was 20 m deep under 58 m steps, so a ray either hit
  the lit skin or did not. Density 0.02 /m, 176 steps, the light march stronger to keep the contrast;
- the shafts under the deck marched through the cloud's own density in steps of 160 m. They ask the coverage
  only: light comes down where the deck is open.
The fine curls are left out where the steps are longer than they are (rays near the horizon).

## Writing a colour that shows as the painting's

`tools/look/paint.py [--exposure e] [--contrast c] [--sky] '#071f43' ...` prints what to write so that a colour
comes out on the screen as given. A set's colour is taken for gamma twice on its way (once as the material's
colour, once by the picture's processing), then goes through exposure, the tone curve and the contrast curve:
an unlit `#3a5a8c` shows as about `#0a1f44`, and a dark colour that is not nearly grey loses its weakest
channel altogether (the alley's walls showed teal). Colours given to the stage itself (sky, fog) are squared
once: `--sky`.

The big dark shapes of the sets are unlit and painted with it, from colours counted in the paintings: the
street's tenement, overpass, ruins, road and sky (gSEQ3), the wasteland's plain, roads and city (gSEQ1), the
alley's far city (gSEQ9). A silhouette of 1996 is one flat tone whatever light is near it; lit, they came out
near black or took the lamp's colour. `T.painted(..., unlit=True)` and `T.flat(..., unlit=True)`.

## Depth by shade

The sets are painted in flat tones, which left walls and ground as one. The ink pass (`render/ink.ts`) now
also shades the whole picture from the same depths and normals: occlusion (a point is in a hollow where its
opposite neighbours' 1/z average nearer than its own - on a flat plane 1/z is straight across the picture, so
floors seen at a slant stay clean) and form (a face is lighter or darker by which way it looks). `Look.shade`
sets it per shot, 0.6 by default.

## Painted and lit; fades; shadows (ninth pass)

- **Painted sets take light**: materials named `unlit_…` that are near and solid (walls, road, doors) are now
  `painted` (`render/toon.ts`): they show 0.62 of their paint by themselves and light adds to it; the far and
  the airy stay unlit. What a lamp lights (`pink_wall`, door) is nearly dark by itself (0.13) and comes up in
  its painted colour only where the lamp reaches. `Stage.lamp2` is a second lamp for a shot.
- **Fades as 1996**: the palette fade adds to every colour and clamps; `Stage.present` offsets the canvas the
  same way with CSS filters (x - s for fades, x + s for flashes) instead of scaling.
- **Shadows under people**: `Actor.shadow(groundY)` - the soft oval the sprites carry; automatic for everyone
  standing on the ground, not in the air or lying (`Actor.NO_SHADOW`).
- **Warm paint and bright steel keep their colour under a shot's cast** (wraps, scarf, skin, blade).
- Set colours go through `tools/look/paint.py` - raw picture colours come out near black.

## The people in the counted colours of a shot (round 16)

1996 paints the same man in other colours in every scene. `shots/colours.ts` has a palette per scene (`NINJA.tower`,
`MUTANT.caught`): for each base paint the colour it has on the screen, lit and in shade, counted on the picture.
`actor.paint(palette, c.stage.current)` after `show()` hands them to the material (`repaint`, render/toon.ts), which works
back through exposure and contrast. A paint near none of the list keeps its own colour; one that comes out as its
neighbour needs an entry of its own (the teeth went the brown of the skin). `show()` clears the palette.

`Toon.pool` does the same for the lamp's pool on a place; `Look.night` takes red and green out of what is over 40 m away.

## Settled by the user: not to be changed by a sweep

The intro's sky is the marched storm clouds and the zooming logo is lit and glossy at its first size. Both were
"corrected" towards the 1996 pictures in round 4 and looked worse; both were put back. See the top of `docs/todo.md`.
