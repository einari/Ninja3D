# The original data

## NINJA2.000

Everything the demo shows is in one file of 2.2 MB: 356 IFF pictures one after the other, no directory.
The executable knows where each starts; the table of those offsets is `file_offsets` in
`apps/web/src/demo/files.ts`, with the demo's own symbol for the first picture of every group (`aSEQ12_NINJA
= 207` is the first of the 35 pictures of the landing). Prefix `g` is a still (a background, a layer), `a` an
animation (consecutive pictures).

Two kinds of picture:

| Kind | | Used for |
|---|---|---|
| `PBM ` | chunky, one byte per pixel, ByteRun1, rows padded to even widths | everything on the 320×256 screen |
| `ILBM` | planar, one bit per plane, ByteRun1 | the credits, in the 640×480 16-colour mode |

Each picture has its own palette of 64 colours (`CMAP`, 8 bits per component; the DAC takes the top 6).
A scene unpacks up to four pictures into the four banks of 64 colours and fades each bank on its own.
Colour 0 is transparent: layers and sprites are drawn over each other by skipping it.

`apps/web/src/demo/decode.ts` reads both kinds whole; the demo's own `DepackILBM` reads only what the
scenes need, the way the original did.

## raw/

`raw/` holds what the 3D work was made from, as files a person can look at:

| | Made by | |
|---|---|---|
| `raw/pictures/NNN_<symbol>[-k].png` | `node tools/raw/dump.ts` | every picture with its own palette, colour 0 transparent. `207_aSEQ12_NINJA.png`, `209_aSEQ12_NINJA-2.png` .. |
| `raw/pictures/index.json` | same | index, name, kind, size, colours used |
| `assets/sheets/<symbol>.png` | same | a contact sheet per group: all pictures of one animation side by side |
| `raw/timeline.json` | `node tools/raw/timeline.ts` | every scene against the music, and every picture group it draws, with how and where |

The sheets live in `assets/` because the cast viewer shows them next to each clip.

## Reading the pictures

The characters, sets and logos were made by looking at these files, not at a video of the demo. The
pictures have more in them than the running demo shows: the full 800-row tower picture, the 1,400-pixel
intro layer that scrolls by in 28 seconds, the ninja on the tower as a whole figure where the demo only
ever shows a part of him. And they hold the colours exactly, before the night palette, the fades and the
flashes.

Contact sheets, cropped to the drawn pixels, were the main tool: the ninja's 15-picture idle on the rock,
the 35 pictures of the landing, the 30 of the fall. They say which way the wind blows (the tails stream to
the right in every intro picture), where the sword sits (over the right shoulder, the sheath to the left
hip), how the mutant holds the kid (by the collar, in his right fist, at arm's length).

Colours were read with a histogram per picture (`tools/raw/png.ts` decodes, a few lines of script
count). The ninja's suit is `#000737` to `#001747` in the pictures: near black, because every scene is at
night. Painted that dark, the 3D suit would vanish under any light. So the character's albedo is the navy a
lamp would show (`#1d2a6c`), and the night of each shot's light brings it back down.

## The music

`assets/original/music.ogg` is the module in `NINJA2.001`, rendered once with libopenmpt by the 2D port. The
demo's 57.1 ticks a second are laid on a clock of its own (`StoryClock` in `apps/web/src/music.ts`), and the tune,
decoded whole (`Tune`), follows that clock. It was the other way round until round 24, and the credits hung: Safari
takes this file for sixteen seconds shorter than it is, stopped there, and leapt over a page.
