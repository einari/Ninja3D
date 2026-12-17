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

## Some things should stay painted, and keep their own scroll

The intro's sky and sea were first one painting each on a fixed backdrop, and the 3D camera trucked past
them. The parallax was the 3D one, not 1996's, and the far city on the right of the sea was never in the
picture. Turning each backdrop by its own layer's scroll in the display list put the city where 1996 has
it, at every second. Then the modelled plain in front hid the painted sea under a dark floor; letting the
ground drop away behind the ridge let the painting take over at the horizon. And the glow layer, which
makes eyes and lamps shine, made every painting soft: they are unlit, so emissive. They are excluded now.

**Model what the camera moves past. Hang what was painted to be far away, and move it with its own numbers.**

## Thin pixels need room

The MELON & SCOOP card has letters with strokes one pixel wide. Its distance field, at one sample per
pixel, smoothed the strokes away; the extruded card had no small print. Upsampling the mask three times
before the distance transform kept them.

## Tools pay for themselves on the first day

The comparison sheet is about a hundred lines. It found the swapped close-ups, the black scenes, the falling
mutant, the camera inside the mutant's shoulder, the kid hanging into a close-up of the mutant's face, the
missing city of the intro and the soft paintings, each at a glance. CORE 3D taught the same lesson; it is
worth repeating.
