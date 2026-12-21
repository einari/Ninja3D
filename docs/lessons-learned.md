# Lessons learned

What went wrong while making Ninja 3D, and what it teaches. Most of it was found with the comparison sheet.

## Look at the pictures, not at what you remember of them

The fight's four close-ups were first filmed the wrong way round: the ninja where 1996 shows the mutant
growling, the mutant where it shows the ninja coming on. The names in the demo (`aSEQ14` .. `aSEQ17`) say
nothing about who is in them; the guess from the order of the story was wrong. Putting the contact sheets
next to the 3D frames showed it in a second. The same sheet showed that the mutant does not fall when he
is cut: in 1996 he stands cut in two, and the next time we see him he is in pieces. The first clip had him
fall over backwards like a man who was punched.

**Name scenes and clips after what their pictures show, after looking.**

## A fade is the palette, and the palette lives in the machine

The opening title card was black in 3D. The demo fades it by changing the palette for 260 retraces without
showing a new frame, and the 3D side read the fade from the last frame shown, from before the fade began.
Then the fight's close-ups were black: they unpack to the fourth colour bank and leave the first one at
black, and the 3D side read the first bank only.

**Take state that changes without a new frame from the machine, live. Take the fade of the banks the frame
draws with.**

## A shell is off everything under it

The mutant's vest was a shell 3 cm off the torso. His shoulders are not torso, they are deltoid masses
added on top, and they came straight through the vest. Then the collar that rises behind his head took its
weights from the nearest bone, which was the head, and flew off with every nod.

**Build a garment off the union of what it covers. Give a garment only the bones it may follow.**

## Colours of the night are not albedo

The ninja's suit in the pictures is `#000737` to `#001747`, nearly black. That is a navy suit at night under
a blue light, not a black one. Painted that dark it vanished in the 3D night; painted the navy a lamp would
show, the shots' blue key brings it back to the pictures' colour.

**Read the colour, then ask what light it was painted under.**

## Match the style before the detail

The first version was made to look good as 3D: soft light, photographic grime, the paintings of 1996 hung
behind it, the letters of the logos extruded from their pixels. Every frame of the comparison said "a game
in front of a picture". The second version changed the style first (cel shading, ink, flat painted
materials, everything modelled, lettering as lettering), and the same models immediately read as the same
film. Then the details: proportions of the faces, the run, the cut.

**Decide the look against the original before tuning anything else. A frame that is right in detail and
wrong in style is wrong.**

## Some things only look right painted, until they are modelled with their own numbers

The intro's clouds, modelled as random metaballs, looked like a carpet of blobs. Painting them by direction
from the camera put the breaks in the clouds where the painting has them; fitting the camera to the
layers' scrolls put the city and the skull where 1996 has them. Neither needed a picture behind the world.

## Letters are not pixels

The first logos were the pictures made solid through a distance field: thin strokes melted, every edge was
a smoothed staircase, the credits were a bitmap on a card that blurred when the window grew. Typed text is
now set in a matching font, drawn lettering traced into curves. The layout stays the original's because
each line is fitted to the box its ink has in the picture.

## Tools pay for themselves on the first day

The comparison sheet is about a hundred lines. It found the swapped close-ups, the black scenes, the falling
mutant, the camera inside the mutant's shoulder, the kid hanging into a close-up of the mutant's face, the
missing city of the intro and the soft paintings, each at a glance. CORE 3D taught the same lesson; it is
worth repeating.

## A sprite is not lit by its background

The third pass put the 1996 frame beside the 3D one at 640 pixels and the cast was the wrong colour in every
shot: painted bright to survive the night, then tinted by each place's lamps. A sprite has its own colours.
Making the people cels with the albedo read from the pictures, and giving the few shots where 1996 repaints
the ninja a cast of their own, fixed all of them at once.

**When every shot is wrong in a different way, the model of the thing is wrong, not the shots.**

## Read the source before timing anything

The walk into the fog started at the cut and took fourteen seconds. `NinjaIntoFog()` holds the first picture
until the fog has drifted so far, then plays 27 pictures in three seconds. The sizes of those pictures are
the walk.

- Look a thing up by the name it has at run time, not the name the build gave it: the neon never flickered
  because its materials are `unlit_unlit_neon_*`.
- A share counted in whole pictures is 8 steps a second. Anything that moves by it (a path, a camera) must
  add how far into the picture the frame is.
- Do not tune a pose by rebuilding: `tools/blender/roto.py` shows it over the 1996 frame in seconds.
- An empty `location.hash` splits into `['']`, and a default parameter does not replace an empty string: the
  viewer opened from the start screen showed nothing.
- `||` separates the steps of `tools/shot/shot.ts`: no `||` in JavaScript passed to `eval:`.

- **A "big head" may be big hair.** Scaling the skull to match the silhouette of a cartoon kid made a slab
  wider than his shoulders. Measure face, shoulders and hair separately on the picture.
- **Count the colours of the figure in each shot, both tones.** The air shot had been "lifted" to full colours
  by eye and ended twice as bright as the shot before it.
- **When a dark colour turns teal, look for a channel that hit zero** - a coloured light multiplying it, or a
  texture generator extrapolating past its dark tone.
