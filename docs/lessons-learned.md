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
