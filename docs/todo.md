# To do — the list we iterate on

Everything asked for and everything found, with enough detail to pick up after a break. The rule: **true to 1996,
100%**, checked **frame by frame against the original**, and **watched playing** before anything is called done.

Marks: `[ ]` open · `[~]` a version is in, only checked in stills · `[x]` done, compared side by side and watched.

## DO NOT CHANGE (the user has settled these - a sweep must leave them alone)

- **Wasteland clouds (intro sky)**: the marched volumetric storm clouds (`StormSky`, `storm.painted = 0`).
  Round 4 replaced them with gSEQ1_LAYER1 drawn flat; the user: "looked better before". Reverted in round 5.
  Differences from the painting's sky are accepted and are not to-do items.
- **The zooming Ninja 2 logo**: lit, glossy, with its glow, at its first size (`glow(0.05)`, key 3.5, lamp
  sweep 80, no 0.77). Round 4 made it flat self-lit red and smaller; the user: "looked better before".
  Reverted in round 5. Not to be "matched" to gSEQ2_LOGO again.
  (Round 21: bloom 0, not 0.08 - the motion blur keeps light above white now, and with 0.08 a fog stood round the letters.)

## How we work (so it is not lost)

- The frame-by-frame book: `docs/frames/README.md`, made by `tools/compare/book.ts` — every 0.2 s (5 a second)
  of the whole demo, 1996 beside the remake, one sheet per second-range. Regenerate a scene after changing it,
  look at every sheet, write what is off into this list, fix, repeat.
- Single moments: `W=480 node tools/compare/compare.ts /tmp/n3d/x.png <seconds>...` (left 1996, right ours).
- Poses by numbers: `tools/blender/roto.py <who> out.png <seconds> --pose "<expr>"` (Blender open, add-on on).
  `H(L=(x, y, z))` is measured **from the shoulder**; x below about -0.55 crosses the chest.
- Builds: `tools/build-models.sh characters <id> [--generate | --anims --force [--only=a,b]]`,
  `tools/build-models.sh sets <id>`. Check `uptime` first, `nice -n 10`, one heavy job at a time.
- Order asked for this round: **environments first** (shade, shadows, smoother, lights that really light), then
  the characters, then the sweep through the book.
- Blender MCP: the built-in MCP extension was switched off in `~/.pi/agent/settings.json`; fixed; needs a pi
  restart before the tools show. Until then `tools/blender/live.py` (socket 9876).

## Round 24 (leftovers, credits, mutant-up, timing) and the game

- [x] Credits hung on one page and leapt over the next: the story has its own clock now (`apps/web/src/music.ts`), the tune follows it. Every page fades out whole.
- [x] `mutant-up`: camera nearer and higher, looking down; his body fills the vest, his arms are in it (clip `rise`).
- [x] Timing of all scenes measured again against 1996; laugh, cut, walk away, street and flight refitted.
- [x] The game at `/game/`: see [the game](the-game.md). (Asked for as first person; then: camera behind him, actions on keys, not mouse buttons.)
- [x] The game, second round: camera like Super Mario 64's, never leaning; street lamps with cones; loose things to push, cut, smash, carry and throw; sword away and fists;
  the Ninja shoots up, tumbles and falls (the demo's `leap`, `tuck`, `fall`, `tumble`, `land`), also off a roof; Xbox controller and its screen; sounds for all of it.
- [x] The game, third round: crates, cars and tyres can no longer be seen into; carrying done anew for all of them; the Mutant can be played; the four stand in a circle on the start
  screen (controller, keys, mouse); the chase after *Subway Surfers*, two streets, each runner with somebody else behind him.
- [ ] The game: walls of tyres, cars, stalls and burning drums are still fixed. The controller was tested with a simulated one only.

## Round 23 (the skull, and what round 22 left)

- [x] Skull on its stake (intro) sculpted anew after gSEQ1_LAYER3 (`skull` in blender/sets/wasteland.py): long cranium tipped back, sky through both sockets, jaw hanging open
  with a hooked chin, stake spreading like a root; light and black laid on as paint from the camera's side.
- [x] City chase: the mutant in 1996's colours (`MUTANT.far`, `MUTANT.chase`), clear blue far off, teal near; he leaps over the edge (`LIFT`) with a black shadow under him.
- [x] `ninja-close` has a clip of its own (`rush`): round sloping shoulders, hanging arms, fist before the belly; the scarf's knot with two loose points (prop `knot`).
- [x] `surprise`: body more upright, vest closer, the collar's folded corner with its black inside (`flap_piece` in mutant.py, prop `flap`; made for that one camera).
- [x] (round 24) Left: the lunge at the end of the city chase hides his face (1996 shows it, lower down); in `surprise` the chest shows where 1996 has only throat;
  `ninja-close`: the two arms swing less apart than in aSEQ16.

## Round 22 (chase, cut, alley fence, wrecks, tumble)

- [x] City chase: the ground to the left is one visible slope (two hollows hide the runners: behind the crest, behind the slabs); boy and mutant run ON it. The near masses of the street are in the ink buffer (`world.ts`), so nothing behind them shows through; the pier stands on a footing.
- [x] Every `lit_` material is lit by the lamp alone (paper, kerb and rubble caught the moon). Hill top `lit_top`, pavement `lit_pave`; the lamp's pool lies on the road, apart from the kerb.
- [x] Mutant's face in `cut` and `head` as in round 20; he looks down when he finds the cut. A change to a shared pose or bone: look at EVERY clip that uses it.
- [x] `turn`: the fence runs to the next building (`only_turn_`), tyres stacked higher behind it.
- [x] Ninja's charge: 0.42 s a stride, streaks inwards (faster than 1996, by the user's wish).
- [x] `tumble`: the arms are one straight line turning through the shoulders, the chest with it.
- [x] Wrecks in `ruined.py`: six kinds of car, damage by name (`harm`).
- [x] Fog bank one thick mass; credits laid over 1996's pages line on line; caught, surprise, charge refitted.
- [x] (round 23) Mutant far off in the chase is greyer than 1996's clear blue, and has no shadow under his leap.
- [x] (round 23) `ninja-close`: his shoulders are still wider and squarer than aSEQ16's round ones; no loose points to the scarf's knot.
- [x] (round 23) `surprise`: the lapel standing at the right of the picture (its black inside) is missing.

## Round 21 (upwards flight, sockets, laugh, belt and scarf, intro back, street, colours everywhere)

- [x] `air`: upright, head forward, the scarf hanging, legs close, left palm to us, sword showing below.
- [x] The ninja's eye sockets are cut in the round and stay black with the red eye in them.
- [x] The laugh: smug, head straight ahead, arms bent and loose (`corner.L/R`, the corners of his mouth).
- [x] Fog: belt and scarf blow to the right, as in the walk.
- [x] Intro: the muscles of the back, arms and legs are sculpted (`body_field`), lit from high at the left, near black between them; legs together;
  the palms have drawn contours. Hard-edged painted patches were tried and thrown out ("way way worse"): do not paint muscles on.
- [x] Street: kerbs, puddles, paper, rubble, the wreck made anew; the mutant comes up over the far hill.
- [x] Colours and light measured in 42 moments against 1996 and against the last commit (blurred to 32 x 24, mean difference).
  Mended: street too grey, charge backdrop too pale, tower washed out by a palette flash, "surprise" without its wall.
- [ ] Left: "caught" is still framed differently (less of the mutant's shoulder and vest, redder fence, the kid's shadow side missing); the collar in "surprise" stands
  higher than drawn; in `ninja-close` the shoulders are flatter and wider than aSEQ16; the clouds in `jump` are thinner; the credits text is about a tenth too big.

## Round 20 (the belt of the house, the worn column)

- [x] Over the vents the wall swells: out at a dark slant, straight up, back in at a pale slant, on the door's wall, the strip, the column and the front
  (`swelling`, `swell` in blender/sets/alley.py). It had two ledges.
- [x] The column has no windows: two worn arch outlines in the plaster, one of them only half there. A large piece is broken out of its upper edge.

## Round 19 (his eyes, his scream, the open hand, the drain again)

- [x] What stuck out of his eye when he is cut: the floor of the socket was painted helmet blue where the eye changes shape. It is black now; only the
  outer corner closes to blue (render/wrinkles.ts).
- [x] The cut: head held up, eyes in the middle of the hollows; at the burst he lifts his face and screams outward (`cut`, c2 to c4 in mutant.py). He looked down.
- [x] Face-off: right palm up, forefinger up and the others curled in, clear of the vest; head level; brows harder; lit like the laugh, no glow on the face.
- [x] Drain: lower arch, seven stouter spikes and a dim row behind them, lip pale over the crown only, a thin edge of lamp yellow.
- [x] Chase: the dark band past the drainpipe is the shaded side of a column that stands OUT of the wall (`COLUMN`); it was a slot. Wider over the joint.
- [x] Chase: the thick pipe comes out of the column's foot through a hole with a collar; it lay loose in the street.
- [x] Chase: the building at the front right is whole (gSEQ4_LAYER2): top of its foot, the house rising behind it, the ragged wall down past the picture (`cut_down`).
- [x] The door: only the upper left corner is cut, the upper right one is square.

## Round 18 (the storm drain, running water)

- [x] Storm drain remade after gSEQ9_LAYER1: a real hole in the foot of the wall (`DRAIN`, `drain_wall`, `drain` in blender/sets/alley.py), a round lip, six spikes
  that stand alone with a gap between them. They were flat blades joined at the feet: a zigzag.
- [x] The pipe runs all the time, and its water runs along the foot of the wall and in between the spikes (`GUTTER` in alley.ts, `Water.stream`).
- [x] The lamp's cone of light stops at the wall: the half inside it shone in the drain's mouth (`wall` in render/sets.ts).

## Round 17 (the ninja, every clip beside its picture)

- [x] Crossed arms woven like real folded arms: left forearm over the right, its wrist into the right armpit, the right hand's fingers on the left arm.
- [x] Every ninja clip laid beside its 1996 picture (34 pictures) and corrected: shoulders up and out, head sunk between them (`low()` in ninja.py); `charge`
  only the arm behind has its elbow up; `leap` elbows thrown up behind in the squat; `fall` legs crossing less; `land` crouch and rise; `walk`, `lookback`, `raise` turned.
- [x] Draw: the camera nearer and higher, the open palm large in front of the blade.
- [x] Turn: the ninja stands square to the mutant (clip `crouch`, no longer the twisted `stand`); a little bigger; car further off; three low tyres.
- [x] Scarf lined with dark red, head rounder, sword lower on the back; kid's hair fuller; wounds redder; the intro's sky darker.

STILL OFF: draw - 1996 looks down more steeply and the blade ends behind the hand; ninja-up - his shoulders wider and he is smaller in the picture; `tumble` - hands bigger
in 1996, legs otherwise in two pictures; turn - the lamp pool softer at its rim, the car hidden by his head in 1996; chase - the fence's far end 35 px off;
caught - no shadow of the arm on the fence; growl - 1996's vest fills the picture (scaling the clavicles up only brings out the arm stubs); laugh - broader olive shade on the
arms (turning the key light does not do it, it has to be painted); fog - the kid's clothes too pink; intro - the cloud greyer than #040428.

## Round 16 (exact colours, the ninja's face, the discovery)

- [x] Kid's head through the fence: he stands 8 cm or more clear of the planks in legs, turn and stand (measured on his mesh).
- [x] The colours: the ink and motion blur passes kept linear light in 8 bits, so every dark grey was rounded to teal or
  maroon by itself. Both are half floats now (docs/the-look.md, Traps). The ground of the alley, the street behind it and the walls repainted to the counts.
- [x] The people are painted per shot in the colours counted on that shot's picture: `shots/colours.ts` (`NINJA`, `MUTANT`), `Actor.paint`.
- [x] The lamp's pool is one yellow, #967d00 (`Toon.pool`); the intro's far night navy (`Look.night`).
- [x] The patrol car is the bubble car of 1996 (`cars.bubble`).
- [x] Ninja: the left forearm crosses over the right, traced from aSEQ7_HEAD; narrower face, thin red eyes, scowl; no sheath on his back in `raise`.
- [x] Mutant discovers the cut: grim, looks down, fright, pain, scream (`cut`).
- [x] `turn`: camera fitted again; mutant, ninja and car nearer the places of 1996.

STILL OFF: turn - the pool softer at its rim than 1996's, the tyre stacks too tall, the ninja smaller, the car whole beside him instead of behind his head; chase - the fence's
far end 35 px off, no patrol car; caught - the kid's hair less full, no shadow of the arm on the fence; growl - 1996's vest fills the picture; laugh - broader
shade on the arms in 1996; the mutant's neck wound darker than #b60000; fog - the kid turned otherwise, his face up; intro - the sky greyer than #040428 where the cloud is.

## Round 15 (the left arm over the right, a still hand, wrinkles from the expression)

- [x] Crossed arms: the left forearm's swell runs over the right wrist; a dark gap between the wrap and the first finger.
- [x] Landing: he gets up and stands still, only the cloth moves. The pile lies on the ground (it hung 24 cm over it: the unseen crossed arms
  were counted when he was set on the floor).
- [x] Tower: pale light on the legs. Growl: one great arch on the belly, shoulders under the vest. Head: a full upper row of teeth.
- [x] Charge: bigger shoulders, the fist before his belly and not his face. Laugh lit from the upper left. `guard` no longer sinks into the floor.
- [x] Mutant's wrinkles are made by the expression (docs/characters.md, Round 15).

Open:

- [ ] Laugh: 1996's arms have still broader dark olive shade.
- [ ] Growl: 1996's vest fills the picture; ours stops at the shoulders.

## Round 14 (crossed arms sculpted, the squint, the lamp)

- [x] Ninja's crossed arms sculpted as aSEQ7_HEAD draws them: great near shoulder, long front forearm, wrist in its bandage, three fingers over the bar.
- [x] Mutant's folds are his own skin, pushed up by the squint; eyes come to a point; upper lip in two halves, his left higher.
- [x] Growl and scream lit from above, as from the lamp over the door; yellow falls off to orange, olive to brown.
- [x] Body broader, collar wide round the head and grown together with the vest.
- [x] Head scene turned more to us; surprise with a smooth forehead and an open eye.

Open:

- [x] Growl: 1996 has one great arch at the top of the belly and hides the shoulders wholly under the vest.
- [x] Tower: no pale highlights on the legs.

## Round 13 (one backdrop, crossed arms, the mutant's head)

- [x] Tower scene: the alley's own ruins, without the fog. The old tower set is gone.
- [x] The ninja's arms really crossed; the sword much longer.
- [x] Flickering walls in the ruins (docs/sets.md, Round 13).
- [x] Mutant: head, expressions and light after `surprise` and `head`. Laugh with a shaded side.
- [x] Blood on the walls in 1996's reds and shapes; the splash over the kid is back (it had ended up inside the pillar).
- [x] Chase: ragged end on the building opposite. Lamp pool yellow. Legs purple. The ruins clear over the fog in the last scene.

Open:

- [ ] (teeth done in round 15) Head: the upper teeth are a narrow group, 1996 has a row right across; the neck's stump on the head is short.
- [ ] Laugh: 1996's arms have broader dark olive shade.
- [x] Charge: shoulders wider in 1996.

## Round 12 (one alley, level cameras)

- [x] Chase: the same alley as every other shot. gSEQ4 is seen from high over the street at the corner of the door's building;
  the pale wall at its left is that building's side on the street (`street_side`), now there in all shots.
- [x] No camera is tilted: `caught` and `turn` were; `Stage.shoot` no longer takes a roll.
- [x] Kerb with two bends round the corner, the street a hand lower. Vents of broad boards close together. Door flush in the wall,
  its upper corners cut off, a thick step.
- [x] Round pipes: drainpipe with sleeve, valve and a wide mouth to the street, water dripping into a pale puddle; on the
  right wall a thin whole pipe and a thick broken one.
- [x] Chipped walls: pieces gone from the plaster, bites out of the pier's edges, rubble below.

Open:

- [ ] Chase: the fence's far end lies about 35 px (of 320) off the painting's; the building opposite is cut off lower. The patrol car is left out there.
- [ ] Turn 80.5 s: the camera is about 1.5 m higher than the painting's, so that the kid shows over the planks.
- [ ] Legs: mutant and kid stand larger and nearer the right than 1996's.

## Round 11 (the mutant's face, the alley's details)

- [x] Mutant's face: raised folds on forehead and temples that come and go with his mood, brows that slant, lips that part,
  a wider mouth, two nostrils, deeper jaw; every clip's expression set again. Surprise: head turned back. Laugh: head to his right.
  The cut-off head thrown back, bigger.
- [x] Alley: drain with spikes under a leaning lip, coffin-shaped door, hooded lamp, cracks all over, junction boxes.
- [x] Ruined city: the wrecks are cars (saloon and estate), nearly twice the size, two heaped on the others.
- [x] Face-off before brown planks; charge framed closer; legs upright; the kid in the fog turned, feet to us.

Open:

- [ ] Lamp's pool still softer, smaller and more orange than 1996's yellow oval.
- [ ] Face-off 103 s: 1996's shoulders are wider in the picture, his head smaller.
- [ ] Charge 109 s: 1996's near fist swings up beside the chin; ours stays low. His shoulders are more hunched there.
- [ ] Legs 63.3 s: the first foot stands further in and flatter than 1996's heel at the lower left.
- [ ] Landing 97.6 s: the heaped cars are hard to make out in the haze.
- [ ] Still open from round 10: chase 51-53 s, tower feet, the intro's haze, the scarf in the pile, stand 116 s.

## Round 10 (poses against 1996, the mutant's build)

Done, each looked at beside 1996:
- Ninja: flight (looks up, arms fumble, palms away), landing as a pile, beckon, jump timing, crossed arms (left tucked under, right over it), charge (fists higher), sword draw (left palm out with the fingers up, right fist raised, blade level). The sleeve no longer comes through the bandage.
- Mutant: wider cheeks and mouth, rounder crown, ears out; trunk, vest and trousers wider; the armholes lie up against the shoulders. In `loom` he turns his upper body.
- Kid: rests on the planks, both palms on them, eyes on the mutant, slower breath. Tyres stand clear of the fence.
- Alley: ONE place for all its shots, only the camera moves. The fence shuts its east end with the kid against it, the ninja comes in from the street in the west, behind the mutant; turn, landing and fog see that same street. Door shut. The pier is thick with a bite out of it, both walls stand on a built-out foot with a sloping shoulder, the landing is darker.
- Puddles mirror what stands by them (`render/water.ts`), laid out from gSEQ9_LAYER1.
- The door lamp's pool is a real spotlight with a hot spot and an even falling off; the painted pool and its polygons are gone.
- Everyone has four fingers (three and a thumb). Face-off: the mutant's left palm up, half clenched. Beckon: the ninja's left arm bent over his head, the hand level.
- Cuts are painted only on him (stencil, `bodyMask` in render/cuts.ts). Credits fade to black. Slash wider and later.
- Intro: rays a quarter as strong, darker and bluer sky and plain; the skull turned to show both sockets.

Open:
- [ ] Chase 51.4-53.2 s: the kid's hair, then the mutant, should show over the near slope at the lower left. A path through (-15, 17) was tried: still hidden, and the mutant went behind the pillar at 52.3. Taken back.
- [x] (round 11) Legs 63-65.7 s: the ninja's hand shows at the top (1996: legs only), his legs lean where 1996's stand straight, the first step has only one leg in the picture.
- [ ] Tower feet 66.5 s: the front foot should come towards us, bigger.
- [ ] Intro: the haze still greys the city; 1996 has it darker and sharper.
- [ ] Pile: the scarf is a ball, 1996 has it flat with the eyes over it. Head 126 s: the mouth wider. Fog 135 s: the kid lower and turned.
- [ ] Stand 116 s: 1996 shows the door nearer and the ninja side on.
- [x] (planks, round 11) Face-off 103 s: 1996's mutant fills more of the picture, before brown and purple planks; ours stands before the dark fence.
- [ ] Lamp's pool is smaller than the painted one of 1996.

## Round 9 (environments, the flight, the end)

Compared with 1996 in stills over the whole demo, and run in real time from 6 to 130 s (60 fps, no errors). Not yet
watched by a person from end to end.

- [~] Intro: light shafts through the clouds, the city's shadows towards the ninja, the lightning on his plateau
      (`render/moonlight.ts`); his pose upright, breathing; the great boulder with its overhang (`great_boulder()`).
- [~] Street: a hill with the lamps down it, real spot lights and their pools, the wreck on its own side of the road, the
      bar's door, the broken glass bridge with see-through glass, the far city floating behind.
- [~] Alley: one place for every scene, only the camera moves; the fence and the tyres behind it; the kid on the ground
      with his back to the fence (caught, legs, turn); the mutant already turned in `turn`; the ninja to scale.
- [~] Flight: vertical motion blur that thins out into the cloud mountain; run towards us: radial motion blur, the six pictures.
- [~] The cuts: traced lines (`render/cuts.ts`), drawn in 1996's order, then the burst; the head slides until the fog cuts in.
- [~] Fog: the mutant in pieces (`Actor.limb`): a glove, an arm with its cut end to us, a boot and leg.
- [~] Scrubber: dragging selects nothing; a jump while paused draws on until the new place's materials are ready.
- [ ] Chase (51.5-53 s): in 1996 the kid's hair and then the mutant show over the near slope at the lower left; our mound hides them.
- [ ] Slash (113.6 s): 1996's white blade is wider and higher in the picture.
- [ ] Head: 1996's mouth gapes wider across the face; his cut-off neck is longer and the vest bluer.
- [ ] Fog: 1996's kid lies lower and turned; the blood on the left pillar runs over the plinth; there is some high on the right wall.
- [ ] Flight: one frame of 0.12 s when the clouds come in (about 87.5 s), the first time only.

## Round 8 (mutant, kid and ninja remade; environments refitted)

- [~] Mutant, kid, ninja made anew; alley, its open end, the tower, the plank wall and the clouds rebuilt (docs/sets.md).
      Compared with 1996 in stills across the whole demo; **not yet watched playing from end to end**.
- [~] Street: the far city stands in lit haze, the pipe, the pale lamp post and the purple mounds are in; the bridge's haunches
      and the ruin's edge are still straighter than the broken ones of 1996.
- [ ] `turn` (80 s): 1996 has the patrol car behind the ninja and the ground dark; `stand` (115 s): the ninja is larger there.
- [ ] Charge (105-110 s): his shoulders and arms are heavier in 1996, the head smaller against them.
- [ ] End (130 s): the kid lies further off and the cut ring of the mutant's neck is in the middle of the foreground.

## A. Environments (first)

- [ ] A1 **Shading and depth everywhere**: things must read as solid — walls against ground, near against far.
      The first pass (`Ink.shade`: occlusion and facing, in the ink pass) is subtle; street's far city and hollow,
      alley's far city, the tower's town still read as flat cards.
- [~] A2 (people have their sprite shadows: `Actor.shadow`, automatic on the ground; sets cast into the key's
      shadow map - weak in the night looks; lamp posts/cars do not visibly cast yet) **Shadows from things**: figures, cars, lamp posts, the overpass, the cables must throw shadows on the
      ground and walls. (The key light has a shadow generator; the sets do not all receive/cast.)
- [~] A3 (painted walls take light now: `painted` materials, own 0.62 + lit 0.6; the bar's wall and door are dark
      but for the street lamp's dome (`Stage.lamp2`) and the neon's pink (`Stage.lamp`, flickers); alley door
      lamp was already a spot. Tower windows, wasteland: nothing yet) **Lights that light**: the lamps hanging on the buildings (street lamp by the bar, the neon sign, the
      alley door lamp, lit windows) must light what is near them — wall, ground, figures — with their colour.
      The neon's pink must be on the wall, the door and the ground and flicker with the sign.
- [ ] A4 **Smoother**: faceted/blocky shapes (boulders, walls' edges, the hills' grid, far skyline steps), hard
      bands in painted textures, the pixelated look of blown-up paintings.
- [ ] A5 Street: the bar's house founded in the hill `[~]`; the hollow's far side is a hard dark slope; the wreck
      sits too high; the road's two hills (`ground()` in `blender/sets/street.py` == `streetGround` in `city.ts`).
- [ ] A6 Street: the bar door is a lift door `[~]`; the Wildhorse sign is neon, flickers like a broken tube, with
      glow round the letters `[~]` — check playing.
- [ ] A7 Tower shot: mist/fog banks behind him as in the end `[~]`; the pan is some rows ahead of 1996 at the
      thighs (at 70.5 s we show the sash, 1996 the thighs).
- [ ] A8 Alley: the lamp's cone shows behind the mutant in the look-up/roar shots (1996: plain dark); the far
      city behind the alley is flat.
- [ ] A9 Intro: clouds free of the dotted pattern `[~]`; the non-logo text readable `[~]`.
- [ ] A10 Cars are cars `[~]` (saloon, patrol, van in `blender/sets/cars.py`) — check each against the pictures.
- [ ] A11 **Nothing pokes through anything**: hidden triangles showing, seeing through things, Z-fighting where
      faces lie on each other, limbs/cloth/hair through bodies, bodies through sets (feet in the ground, the
      sword through the back), cards cutting figures. Look for it in every sheet of the book; lift apart, cull,
      or give depth bias. Applies to characters as much as sets.

## B. Ninja

- [~] B1 (fitted by roto over aSEQ7_HEAD: level forearms, both fists showing) **Arms crossed (`cross`, aSEQ7_HEAD)**: the classic fold, as the user's two references: both forearms
      level across the chest, stacked; his left hand lies flat on top of the right upper arm, fingers showing;
      **the right hand shows too**, gripping the left upper arm (not tucked away). With his proportions: the
      huge shoulders above, forearms high under the scarf. Current: level but low, fists, right hand hidden.
- [~] B2 (0.05/0.044 now) **Sash tails too thick**: the flying part must be thinner (now 0.095/0.085 wide ribbons with a tube
      section). Thin cloth, as the scarf's.
- [~] B3 (`SWELL` = 1.4 s in every clip, `windy().make(dur, loop)`; delays in seconds) **One speed of waving, throughout**: scarf and sash wave at the same, slow speed in every clip and
      shot (now the gust is "one swell per clip", so a 0.5 s clip waves five times as fast as a 2.4 s one).
      Make the wind's clock seconds, not clip share; same in all clips; sash = scarf, out of step `[~]`.
- [ ] B4 Tails must not pass through the body (no collision on them now; they leave the knot behind him).
- [~] B5 Anatomy: wedge back, narrow waist (`torso_field(waist=0.7, lats=1.35)`), arms 1.8/1.9. Legs thinner
      still; check every shot for the new bulk (charge, landing, end).
- [~] B6 Sword longer (`SWORD_BLADE` 1.55, grip 0.4).
- [~] B7 Sash: band high on the waist, knot at his LEFT hip a little behind, two tails. "Analyze the belt and the
      knot much more": re-read aSEQ1, aSEQ7_BODY, aSEQ11, aSEQ12, gSEQ20, aSEQ22 at four times size; the knot's
      shape (a turn of cloth round the band), the band's folds.
- [~] B8 `stand`: heavy breath in the last six of sixteen pictures; in step with the pictures.
- [~] B9 `tumble`: wheels the left arm, pedals; legs pedal too little; right arm.
- [~] B10 (he turns: foot swivels, hips and shoulders come round; the mutant straightens and turns; kid cowers.
      Legs now purple. Check playing) **`stride` (landing scene's end)**: he strides AND turns to face the mutant; from that view the mutant
      turns his head towards the ninja; the kid is in the picture too. Ours has none of the three.
- [ ] B11 Wraps read tan where the intro draws them dark purple; coming on (aSEQ14/16) darker and slimmer than
      drawn.
- [ ] B12 Landing: palms flat to the camera; one leg straight up in the crumple; ready-to-fight, no beckon `[~]`.
- [ ] B13 Tower close-up: scarf tails and hilt in the picture as drawn.
- [ ] B14 Sword draw (gSEQ18), guard, walk: frame by frame.
- [ ] B15 The dissolving ninja keeps a faint outline for a second in the fog.

## C. Kid

- [~] C1 **Dead pose looks weird**: redo `lie` from the pictures of the end (gSEQ22_BACK/LAYER1): how he lies,
      limbs, head; 100% still.
- [~] C2 (lids shut in `lie`, in the face's tone; seen shut close up from above) **Eyes still open when dead**: the lids are in the `lie` clip (`lids` bone scale 1) but do not show
      shut on the page — find out why (bone not in the export? lids inside the head? another clip's scale left
      on?) and fix; verify in the end scene close up.
- [ ] C3 (third try: one sculpted flame; still a crown of spikes from most views. 1996: chase sprites a
      swept-back flame, end picture a soft pale mop. Needs a proper reference fit, maybe hair cards with alpha)
      **Hair looks weirder than ever**: the sculpted tufts stand like a crown. Redo from aSEQ3_CHASE /
      aSEQ5_MKID: big flat yellow spikes swept back, a few of them, flat-shaded with a darker under tone.
- [ ] C4 Whole kid closer to the original animations: head size, face, sweater `#730037`, proportions, the run.
- [ ] C5 Small and dark in the end scene.
- [~] C6 (chase paths re-measured from the pictures one by one; check cadence playing) **The kid runs slower than the animation says**: his legs' cadence and his speed over the ground must be
      the pictures' (aSEQ3_CHASE / aSEQ4_CHASE): count the pictures per stride and the ticks per picture.
- [~] C7 (clip `hop`, used where the pictures have him off the ground) **He has another animation where he jumps up over the hill** at the start of the chase (aSEQ3_CHASE):
      a clip of its own (`hop`/`vault`), not the run. Find the pictures, make the clip, use it there.

## D. Mutant

> The mutant was made again from scratch after these were written (new mesh, rig and 14 clips; the shots refitted).
> D-legs, D-vest, D-watch, D-stance, D-surprise, D-face, D-round7, D0..D3 are about the versions before it.

- [x] D-legs **Stray trouser lump between the mutant's legs** (fixed round 7: trunk cut off below the hips, a slot cut between the thighs; check from below in a wide stance) (seen in Blender, front view, rest pose): a flap/blob of
      the trousers hangs in the crotch between the thighs, with a dark notch above it - a piece of the pants shell
      that should not be there (the `pants` piece in `blender/characters/mutant.py`; check its field where the two
      legs meet, and the weights there). Fix in the mesh and look from front and below.
- [ ] D-vest **Vest gaps over the shoulders and at the flanks** (skin showing through): the shell hangs off the trunk's
      core, the deltoid balls and trapezius stand out of it. Tried a body-hugging field and shoulder caps: both broke the
      shape (a box of vest / flat plates) and were reverted. Now only painted over (vest colour on the skin where the vest
      should lie), NOT fixed in geometry. Needs the shell built from the body (`B`) with a proper offset, tested with the
      arms raised.
- [~] D-watch **Left wrist band as a watch**: case, bezel, dial, hour marks, hands, strap stitching and buckle are
      modelled and painted in `cuff` (mutant.py); not yet looked at close up in the viewer.
- [~] D-stance **Stance (aSEQ13)**: upright now, fists CLOSED (was open fingers), hands low then raised by 0.3 s as the
      pictures change; camera pulled back to 2.5 m. STILL OFF: the original's torso is a broader barrel with a smaller
      head, the left fist (blue cuff) thrust at the lens at chest height, the right one low at the left.
- [~] D-surprise3 (round 8, user: eyes never pop out, the head NEVER turns, vest has a collar, nose more visible, straight lips,
      neck colour): clip `surprise` = body upright and square, head neutral on the shoulders, the neck lifted 0.16 m (`locs`
      on `neck`, now keyed for any bone) so the head rises over the shoulder; alley.ts puts the camera at his right side.
      Eyes: a flat black almond + red oval decal on bones `sockL/R` (shrunk to a slit, never grown); lips: two yellow
      plates on `lipU/lipL` (shrunk away in every other clip); teeth/tongue on their own bones. Neck painted the dark
      yellow-brown of the shaded skin. Collar: ring round the head to ear height (it stands up as two horns in aSEQ13).
      STILL OFF: the collar's shape and its black inner hollow, the chin, the nose shape, the olive/black below the jaw.
- [~] D-surprise2 **aANGRY**: the head no longer moves (it is the same twelve pictures with only the face changing): eyes
      grow (bones `eyeL`/`eyeR`, scaled), the jaw opens a little, then the mouth shuts and the eyes narrow to the angry slit.
      Still OFF: the yellow face plate is a broad band down to the chin in the side drawing (ours only a thin strip), the
      nose/chin profile, and the collar: in 1996 a tall padded collar stands round the neck, the front hollow black.
- [~] D-face **Head far from the original**: narrower (width 0.98), lower crest, smaller jaw/mouth, chin forward. Frontal
      pictures (aSEQ17) still have a broader head, a pointed crown and a black bar across the eyes.
- [x] Fists closed in every mutant clip (run and the rest used CLAW/OPEN/RELAX).
- [x] `tools/compare/scrub.ts <scene>`: original and 3D side by side / above / overlaid, with slider and play.
- [ ] D-round7 (this round) Mutant sweep against the separated 1996 pictures (`docs/frames/mutant/`): surprise
      (head in true profile, nod only) and turn (upright, back to us, does not turn) done; still to do: faceoff
      (aSEQ13: front on, wide stance, fists out, camera at his chest not his knees), mutant-up (aSEQ15 chest/vest),
      legs (small bent figure at the door), caught, laugh/cut/head framing, closed mouth shows jagged teeth and
      tongue in profile, head profile too ape-like (nose, snout) against the flat drawn face plate.
- [~] D0 **Mutant `run` near the camera (aSEQ3_CHASE 32-42)**: 1996 has him upright, striding, both huge gloves
      reaching forward for the kid; ours is a hunched gorilla with the head down. Drawn 1.7 times his size there.
- [~] D1 Startled (aANGRY): by the clock, fixed camera; shows less of the red eye than drawn.
- [~] D2 Nothing between the legs (trousers' seat).
- [ ] D3 Vest's lower edge ragged; fighting stance's legs and fists against aSEQ13 after the chest change.
- [ ] D4 run, reach, loom frame by frame; the head turn towards the ninja (see B10).
- [~] D5 Laugh upright, head back, slower; cut drawn on the body; check playing.
- [ ] D6 The cut: spatter thin; camera a little too far round.

## E. Shots, effects, timing

- [~] E1 (3rd try, the real cause of "the final words never come" as far as it can be found: our own even
      schedule ran five seconds ahead of 1996 and took the last page away three seconds before the tune ended.
      Now the shot follows 1996's OWN pages and fades (`m.credits.page/text`): every page as long as 1996 had
      it, the last one - "Thanks to everybody at Funcom!" - up from 188 s and standing when the tune ends at
      191.8 s, on until 194.6 s, then page and logo out together (black at 197 s). Checked at nine moments
      against 1996 page for page, and a whole run from the start screen in Chrome with the tune playing went
      through to the end. If it still stops early for the user: which browser? Safari before 18.4 cannot play
      the Ogg Opus tune at all.)
- (older note) (2nd try: in Chrome with the tune playing all eight pages show, 190 s the last; the only leap in the code
      was at the tune's `ended`, to the file's claimed length - now it goes on from where the tune stopped. If it
      still ends on page 7 for the user: ask which browser, and log `audio.currentTime`/`duration` at `ended`.)
      **Credits end on "Kim M. Jensen"; the last pages (Norsk Ninjautleie…, "Thanks to everybody at
      Funcom!") never come.** Frozen frames show them, playing does not: the clock that drives the pages
      (`c.m.time - c.m.credits.start`) or the music's end stops the demo early. Reproduce playing with sound,
      fix so all eight pages show, each the same length, the last one standing as the music ends, then fade.
- [ ] E2 Sword swings: second swing's hook at the right edge; half a picture early.
- [ ] E3 In the air: open-armed pose seen too much from behind; framing bigger and further left.
- [ ] E4 End: ninja looks at the camera, turns, walks slowly into the fog `[~]`; remains stay.
- [ ] E5 Charge: surroundings blurred, camera on the torso, eyes into the lens, hands close `[~]`.
- [ ] E6 2035 card.

## F. Tools, viewer, docs

- [~] F1 Viewer: characters, clips, places; 1996's pictures play beside the clip. Reachable from the start screen.
- [x] F2 Frame-by-frame book at 5 a second (`docs/frames/`), kept up to date.
- [ ] F3 Docs updated at the end of each pass (`animation.md`, `sets.md`, `characters.md`, `the-look.md`,
      `checking.md`, this file).

## Log of the sweep (what each look through the book found)

(appended as we go: date/commit, scene, what is off, what was done)

### Sweep 1 (book made from the build after commit "Ninja: both fists show…")

- **intro, -2..8 s**: (1) our picture fades in from about -1 s; 1996 is black until 2 s and fades in 2..4 s.
  (2) Sky: 1996 is deep navy, nearly black above, with ONE lit cloud mountain (white-blue) at the left over the
  horizon; ours is an even purple-grey with a bright vertical streak in the middle and a bright band along the
  horizon — wrong colours and wrong composition. (3) A dark post stands in our picture from 2 s; in 1996 the
  red-brown post comes in from the right edge at 7.5 s as the picture scrolls. (4) Our ground is black; 1996 has
  the blue plain with lighter patches and the red-brown rocks at the bottom left from 3 s.

## Done earlier (checked side by side)

- Mutant close-ups whole (chest, mouth inside, ear discs, crest); laugh upright; cut lines on the skin
  (`Toon.cut`); sword swings as crescents on black (`Effects.swipe`); charge with rushing shards
  (`Effects.rush`); cars; the bar's house founded; depth by shade first pass; credits page fits the picture;
  viewer plays 1996's pictures; two hills on the street; alley door lamp a real softened spot; air clips;
  `.blend` as the character source; ink at a third of its width in the colour's darker tone; cel characters.
- **intro, 8..18 s**: (5) REGRESSION fixed: the plain had gone black — the new painted-and-lit rule took the
  wasteland's far ground as a near wall; the wasteland stays unlit now. Re-check its colours against 1996 (blue
  plain with lighter patches). (6) The skull on its stake: 1996 grey-brown skull, eye sockets, on a thin crooked
  stake in a red-brown rock; ours a red ball on a straight post. (7) Lightning 10.2-10.8 s: 1996 lightens the
  whole picture twice and keeps every shape; ours turns the sky flat white-grey and leaves the ground black.
  (8) The city: 1996 light blue towers with lit windows before the lit cloud; ours a black silhouette with
  needle spires too thin and tall. (9) Sky still purple-grey with one white blob.
- **intro, 18..28 s**: (10) Fade-out: 1996 is black by 24.6 s, ours fades 24.8..25.4 (half a second late; and
  the fade-in is two seconds early, see 1): the intro's brightness does not follow 1996's palette fade.
  (11) Lightning 21.2-21.8 s: 1996 flashes the NINJA pale (beige-pink, lit) twice; ours whitens the sky and leaves
  him dark. (12) A pink/magenta post stands by his right foot from 21.4 s (a `post` material lit wrong).
  (13) He is drawn a little smaller and further left in 1996, all of him in the picture standing on the rocks.
- **FIXED for every scene (1, 7, 10, 11 and the city's early fade-in)**: 1996 fades by adding to each palette
  colour, clamped; we dimmed by multiplying. Now the canvas is offset the same way (`Stage.present`: CSS
  `brightness(1/c) contrast(c)` = x - s; inverted twice = x + s for flashes). Fade-ins come as late and fade-outs
  go as early as in 1996; lightning lifts the whole picture, people too, and keeps the shapes.
- **logo, 28..34 s**: the NINJA logo is about a quarter bigger than 1996's all the way (29.4 s: 80% of the width
  against 60%); in the first second 1996 is flat bright red (#aa0000), ours dark maroon with gradients.
- **city, 34..38 s**: framing of the first pan differs: 1996 shows the dark tenement at the right with its fire
  escape and a string of ragged flags across the whole top; ours has the flags smaller and squarer, a light arch
  shape (the plume) in the middle that 1996 does not show until later.
- **city pan, 38..48 s**: the pan keeps time (the sign comes in at the bottom at 41 s in both). The LEFT half is
  built wrong: 1996 has a massive dark overpass/tenement filling the upper left (flags strung across it), with
  an arch opening low at the left through which the ruins and the light shafts show; only a strip of sky. Ours
  is open sky above a thin overpass beam, with the pale plume in the middle of the sky. The bar's wall, lamp
  dome, sign and door sit about right.
- **chase, 48..58 s**: re-measured this round (paths from the pictures, leaps, shadows, mutant upright reaching);
  re-make these sheets and check again.
- **alley chase end, 58 s**: 1996's lit doorway is big - a tall pointed arch of yellow light with the mutant and
  kid in it; ours is a narrow cone under a small lamp. Alley walls are lighter grey-blue with stone texture in
  1996; ours dark.
- **caught, 59..63 s (aSEQ5)**: 1996: the mutant's bare OLIVE shoulder, arm and huge fist fill the left 45% (the
  yellow helmet top left); behind him dark machinery; the fence only in the upper right; the kid mid-right, his
  head big, about half the picture tall. Ours: the mutant is a dark navy mass (his vest's back) with a strip of
  olive; red fence planks fill the whole background; the kid smaller. Move the camera so the bare arm and fist
  are what we see; darken all but the upper right; kid bigger.
- **legs, 63..66 s (aSEQ6)**: layout right; our legs thicker and darker than drawn; the doorway (see above).
- **tower, 66..78 s (gSEQ7)**: (a) our pan LEADS by about a second from 69 s to 75 s (70.0: we show the sash,
  1996 the thighs; 72: we the folded arms, 1996 the sash; 74: we arms+scarf, 1996 arms). The row-to-height map
  is one straight line (3.4 mm a row) but he is drawn long in the leg: map by landmarks (soles, knees, sash,
  folded arms, eyes, crown). (b) At the end 1996 shows his FACE three-quarters to our left, red eyes clear; ours
  shows a round hood from behind with a speck of eye: turn the head towards the camera. (c) The hilt behind his
  shoulder: 1996 thick (as his wrist), navy-black, a round dark guard; ours a thin brown stick. (d) Wraps are
  pink-tan (#b36b5b) in 1996, olive-tan under our purple cast: keep the cast off the wraps. (e) His body shows
  lighter purple tones on the muscles in 1996; ours is one flat dark tone.
- **tower FIXED this round**: pan mapped by landmarks of gSEQ7_NINJA (soles 700, knees 510, sash 305, arms 215,
  eyes 140, crown 120) - legs, sash and arms now come at 1996's times; wraps and scarf keep their own colour
  under a shot's cast (`tWarm` in toon.ts); hilt thick and navy with a broad dark guard; head turned to us;
  arms folded level by roto (elbow poles (0.6, -1.0, 0.25), hands L (-0.78, -0.4, -0.13) R (-0.62, -0.5, -0.23)).
  Still off: 1996's shoulders are far bigger (each as big as his head and a half) and the scarf tails fly up
  behind the head; our head is a plain ball - no brow ridge/mask opening as drawn.
- **startled, 78..80 s (aANGRY)**: 1996: the head in profile facing LEFT, half the picture tall, on black; the
  yellow is the FACE (brow to chin) and a crest; round ear disc mid-head; a yellow spike at the back. Ours: the
  head fills the picture, seen from above; yellow on the crown; olive shoulder and the lamp's cone behind.
  Pull the camera back and level, background dark, check the helmet's yellow against the picture.
- **turn, 80..81.4 s**: 1996 from high up: the ninja tall and thin at the upper left, the lit door big in the
  middle. Ours has him crouched small at the lower left and a wide pool of yellow.
- **air, 83..92 s - REDONE**: aSEQ11 is drawn from in FRONT of him and above (hilt at the left of the picture,
  sheath to the lower right; from behind it would be mirrored), not from behind. Camera now in front and above,
  yaw 0; `tuck` hands open; `fall`/`tumble` mirrored (his RIGHT arm wheels, palm to us); streak tube repainted
  in gSEQ11_MBLURR's six blues *through paint.py* (raw colours came out black: the image processing squares
  them); no white speed lines; blur 0.45. Still off: wraps too dark/brown (pink-tan in 1996); scarf tails turn
  bright pink in this light; the wheeling hand's fingers curl; 1996's cloud is one lit mountain with a broad
  shaft of light on flat navy, ours an even grey cloud sea.
- **landing, 92.6..102 s**: timing right (empty alley till 96.8, down at 97, up at 98.4). Ours is still in the air
  at 97.0 (0.2 s late); ready stance: 1996 holds both open hands close before chest and face, compact and
  upright; ours reaches far forward and leans back.
- **face-off, 102.4..104.2 (aSEQ13)**: 1996 stands UPRIGHT, squared, level camera at chest height, the same
  all through; ours leans hard from 103.0 on with a low camera (the fitted FIGHT pose over-leans). Lamp cone
  hidden now (`lampCone(c, false)` in the close pictures).
- **charge, 104.2..106.2 and 108.2..110.4 (aSEQ14/16)**: seen from in front and a little above, torso and thighs;
  body now lit purple (castAdd 0.2/0.1/0.2). The scarf in 1996 is a RED RING round his whole head (a cowl
  framing the face); ours is a thick collar under the chin - model the cowl. Shards: 1996 has big dark-blue
  jagged shapes from the edges, ours faint.
- **mutant from below, 106.4..108.2 (aSEQ15)**: chest lacks the drawn muscle shapes (pecs, ribs in lighter
  olive on darker); bloom halo on the yellow; plain dark behind in 1996 (we show the wall's vents and lamp).
- **roar, 110.4..112 (aSEQ17)**: 1996 mouth wide open, red inside, tongue; ours shows rows of teeth like a grill;
  eye sockets black holes. Yellow stripe matches.
- **startled (aANGRY) REDONE**: side on, facing left, on dark; stood aside from the door.
- **draw, 112.2..113.2 (gSEQ18_ATTACK)**: 1996 from above-front: his head low at the left, the right hand drawing
  the sword up-left (hilt wrapped red-black, level across the top left), the LEFT hand huge and open at the
  right edge reaching at us. Ours: the long blade is a bar across the whole top, body small and dark. Refit
  `draw` by roto now the sword is long. (Blade no longer green: bright steel is exempt from the cast.)
- **swings, 113.2..114.4**: three white crescents in both; ours fire about 0.2 s late and smaller.
- **stand, 114.6..118.6 (gSEQ20_STAND) - REFRAMED**: all of him in the picture, blade broad and white hanging
  down to the right with its flat to us. Still: 1996 leans him forward-left with the left hand out low; the
  mutant is drawn smaller and greyer (in shadow), ours bright olive; our sheath shows as a long black bar
  across his back.
- **laugh/cut, 118.7..124.4**: composition close. 1996 blood: fan of thin lines from the shoulder + bright red
  ring; ours thin lines only, no fan. Camera a little too far round to his front.
- **head, 124.4..128.6 (gSEQ21_HEAD)**: 1996: the head tips back, mouth wide open screaming, the YELLOW FACE to
  us at the left, big red cut face at the neck; ours shows the back of the helmet (blue/yellow dome), a small
  round stump. Turn the head so the face is to the camera; open the jaw; bigger cut disc.
- **end, 128.6..143.6**: kid REDONE flat on his back, feet to us, arms out, eyes shut (seen close from above
  too: nothing pokes through); placed lower left by the blood. Hair still reads as a crown of spikes - 1996's
  is a soft pale mop. Mutant remains: 1996 shows the red cut ring, a big brown boot sole, grey gloves; ours an
  olive lump. Ninja's tails fly out though 1996 has them hanging (no wind at the end).
- **NOT LOOKED THROUGH this sweep**: sheets 132..190 s (ninja walking into the fog, credits). Credits were
  watched playing in Chrome with sound earlier this round: all eight pages came.
- **The book in `docs/frames/` must be made again after each round** (`tools/compare/snapshot.sh`, then
  `URL=http://localhost:5191/ node tools/compare/book.ts`).

### Sweep 2 (book remade after commit bc47b28; fog and credits sheets again after the credits change)

- **end, 132..143 s**: the kid lies flat at the lower left, ninja's tails hang as in 1996, he walks off and is
  gone by 139.8 (1996: 139.6). Off: the kid is nearly black with only his hair catching the light like an
  ember (1996: brown shoes, blue jeans, hands and blond hair all readable) - C5; his hair is the last thing
  to fade (to 142.4; 1996 is black at 141.2); the dissolving ninja is a pale outline from 138.4 where 1996
  has a small dark figure (B15); mutant remains (olive lump vs. cut ring, boot, gloves).
- **credits, 143.6..197 s**: pages now 1996's own, see E1. Our logo is a little duller grey than 1996's white.
- Not re-looked after the last fixes: nothing else changed since the book was made.

### Where parity stands (honest summary, end of this round)

Close: credits; the pan timing of city and tower; landing timing; laugh/cut composition; sword swings.
Recognisably the same but off in look: intro (sky, city, skull), street (left half of the set), alley walls,
air (cloud mountain), faceoff stance, charge (cowl), end (kid's light, remains).
Wrong: caught (aSEQ5 camera), head (aSEQ21 shows the back of the helmet), draw (gSEQ18 pose), turn (aSEQ8
framing), kid's hair, mutant's chest/face detail in the close-ups.

### Round 3 (after sweep 2)

- **head, 124.4..128.6 - REDONE**: the head was read at the wrong joint and sat low, so the camera saw the crown.
  Now placed by the measured middle of the head (0.107 above the hips' joint the shrunk body collapses to),
  face three quarters to us at the left, mouth open, ear in the middle, the cut right of it; lit as bright as
  the picture (helmet blue, not navy). Still off: our helmet has a yellow crest on top where 1996 has plain
  blue with the yellow only as the face's mask (D: model); the body behind is framed from the front-above,
  1996 looks over the shoulder with the cut face slanting and the vest's collar big at the right; body's vest
  darker than drawn. Checked in stills at 124.8 and 127.5 only.
- **caught, 59..63.1 (aSEQ5) - REFRAMED**: the mutant stood further left, turned and 0.3 m up: the bare shoulder
  is the great olive ball left of the middle, a strip of vest at the left edge, the helmet just in at the top
  left, the glove at the bottom, the kid at the right. Still off: 1996's kid is seen from higher up, tipped
  back against the fence with his legs towards us and bigger; ours stands upright; the junk heap behind
  (dark machine parts, a yellow sign) is missing from our fence corner. Checked in stills at 59.3, 61, 62.8.

## Round 4 - user: "Its getting better, but look through the frame by frame and get it accurate. Focus on the
environments, shading, lighting and also the poses for every character and how they look. The Kid is way off
still. Full sweep"

Order: (1) the kid - model and every pose against the pictures; (2) full book remade, every sheet looked
through, environments/shading/lighting first, then poses; findings logged below as they are found.

### Sweep 3 (round 4) - what was found and done, scene by scene

- **Kid (C1-C5) - REDRAWN from aSEQ5_MKID**, the one close picture: colours counted and written through
  paint.py (hair #ffd700, skin orange-tan #cb6b2b, sweater #730037, jeans grey-blue #334f6b, shoes #5b1b00);
  hair one thick yellow mop over the whole top of the head with a fringe and tufts on the crown; head wide and
  round; whites of the eyes big with small black pupils rolled up; bigger hands and shoes; `cornered` slid down
  the fence, legs towards us, arms flung wide, mouth open; dead: small, lower left, sunk in the night
  (`Actor.night(k)`). STILL OFF: the chase sprites (aSEQ3/4_CHASE) draw him differently from aSEQ5 - orange
  hair (#ff9f00) in a flame, head a third of his height, in profile; ours in the chase turns his face to the
  camera at 53.6 s and his head is smaller. The face has no drawn nose/cheek line; mouth is a small hole.
- **intro**: sky REPLACED by the painting's own (render/stormsky.ts `painted`): dark deck, billowed edge, four
  lit openings with a lattice of light, scrolling by itself as LAYER1 does; plain and city repainted in the
  counted colours (they were near black); city a broad low crowd; skull in profile, dark; no stray pole; the
  purple post a stump by his foot; rocks along the bottom; ninja as tall as drawn (87 % of the picture), wraps
  in the purple cast (`castWarm`). STILL OFF: openings are triangles, 1996's are softer swirls with strata;
  no roads/patches drawn on the plain towards the city; city has no domes/bridges; his back muscles are drawn
  in lighter purple, ours flat; his sash tails fly more than drawn.
- **logo**: flat red as 1996 (shines by itself, no gloss/glare/bloom), 0.77 of the size it had.
- **street**: bridge, pylon+dish, leaning ruin placed from how LAYER2 scrolls (13.4 m off, 7.5-8.9 m up);
  far city turned under the camera by 20 degrees as LAYER3 scrolls (`Sets.tiltFar`), and low under the arch;
  the wall flat and dark with the lamp's dome painted on it in the three counted lilacs, lamps add to it;
  door narrower with dark frame; rags on the line; lamp head a capsule, pennant a triangle. STILL OFF: sky is
  flat (1996: dark cloud texture); the far city in the arch is plain silhouettes (1996: light shafts, towers
  in haze); road in front lacks the purple mounds' shapes; the door is too pale.
- **chase (street)**: kid's hair a flame where he runs (own mesh on the bone `flame`, let out by `run`/`hop`/
  `afraid`, off in the alley with `Actor.size('flame', 0.001)`), head 1.9; he comes up from behind the mounds
  (only hair showing at picture 23), leaps in full stride not tucked; mutant comes up facing us, then lunges
  bent double (new clip `lunge`, pictures 38-40). STILL OFF: kid's flame is yellow-gold, 1996's orange with a
  brown underside; his face turns to us too much; the mutant in the lunge is flatter and longer than drawn
  (1996: a hump of back, the helmet between the shoulders); neither casts the long shadow of the sprites.
- **alley**: door standing open with its leaf, crate, barrel, a yellow pool on the ground; vent rings dark;
  legs shot 5.5 m nearer the door. STILL OFF: the walls are plain where 1996 has heavy stone blocks with deep
  joints and pipes; our end wall is too tall/bare above the vents; the lamp's cone is brighter and wider.
- **caught**: drawn askew (camera rolled 0.28), kid standing backed to the planks, no lamp yellow on the ground.
  STILL OFF: the mutant's arm is a smooth sleeve with no vest edge/neck; 1996 has the junk heap (machine, sign)
  where we have two barrels; the kid's legs should come towards us (he is seen from above).
- **tower**: ninja's head 1.14 (was small against 1996), arms folded level one over the other, camera less far
  round (0.3). STILL OFF: 1996's forearms are thicker and the hands lie flat on the upper arms; the scarf's
  tails stream up to the right from behind his head, ours lower; hilt should stand up over the left shoulder.
- **startled**: turned a fifth to us so the yellow shows down the profile. STILL OFF: 1996 is a true profile
  with a yellow band from brow to chin and a blue ear disc in the middle; our helmet's paint (stripe down the
  middle only) cannot give that - the head's paint must be redone from aANGRY + aSEQ15/17 together.
- **turn (aSEQ8)**: camera redone - end wall with vents above, lit door at its foot, mutant and kid small
  before it, ninja big at the left facing us. STILL OFF: 1996's mutant stands upright over the kid.
- **air**: head bowed between the shoulders, camera in front and a little above. STILL OFF: he should hang
  left of the middle; the legs trail up-left behind him in 1996 (seen more from above); cloud mountain.
- **face-off**: mutant square to us, fists out, on the dark of gSEQ13_BACK. STILL OFF: 1996's fists are far
  bigger (nearer the lens) and the shoulders rounder; chest muscles drawn.
- **mutant colours** repainted through paint.py (pale olive, blue, light grey gloves, tan boots).
- **laugh/cut** on the same dark; **head** in profile facing left; remains sunk in the night.
- **Bugs found by the sweep and fixed**: a pale square in the street's sky (far plane cut a hole in the sky
  dome: `far: 8000`); the road ran on up the picture over the far city; light shafts' tops showed as a patch.

### Sweep 3, second half: 92 s to the end (book remade for 76-144 s and looked through)

Fixed from the sheets:
- **Mutant's face** (106-112, 124-128, 78-80): the yellow is a stripe from the crown down the face, broadest
  over the cheekbones, ending at the upper lip; the jaw is blue; the eyes are slanting slits in it (they were
  black hollows right across, with blue between eyes and mouth). `head_paint` in `mutant.py`.
- **Poke-through at the mouth** (seen in the roar, the startled shot and the severed head as black spikes at
  the mouth's corners): the lips were weighted half to the jaw out at the corners and hung across the open
  mouth as a ragged curtain. `Face.rigid` (figure.py): the lips part cleanly out to the corners, and nothing of
  the head is weighted to the neck (he has none; and the cut-off head no longer drags points towards the
  shrunk body). The hole in the face is an oval as wide as the mouth. Cavity narrower (0.021).
- **Severed head** (124.4-128.6): three quarters to us, face at the left, crown up-left, ear disc upper right,
  as gSEQ21_HEAD. `q` in the `head` shot is face right/up/away, crown **up/right**/away (the order matters:
  a first try with them swapped stood it on its head).
- **Face-off** (102.2-104.1): sweep 3's "square to us" stance was wrong - laid over aSEQ13 with roto.py it
  missed every joint. Back to the stance fitted by numbers (trunk swung to his right, left shoulder and fist at
  us) and its low camera.
- **Close faces** (106.5-108, 110.5-112.1): nothing of the alley behind him, a deep navy (the clear colour is
  linear: `#03020a` shows as 1996's #1b1737), no fog, less blue lift (shadows stay olive); arms hang (aSEQ15
  shows none); jaw 36 in the roar; camera nearer in the roar.
- **Sword draw** (112.1-113.2): refitted by roto.py --pose: fist with the hilt above and in front of the head
  at the upper left, blade level to the right, open hand beside it; camera puts his head lower left; lit
  purple as the charge (he was a black shape with the blade as a bar across the whole picture).
- **Pale fists** in charge and draw: new `Look.skinAdd` / `Toon.skin` (added to skin and wraps alone).
- **Stand** (114.6-118.7): ninja 1.3 m nearer through a wider lens: the mutant is two fifths of him as drawn
  (was more than half) and the doorway smaller.
- Tried and taken back: the charge bent far over and seen from above, to get the face inside the scarf's ring.

STILL OFF after this half (in order of how much it shows):
- [ ] **Charge**: 1996 draws the scarf as a hood round the whole face with the knot standing up over the
  head; ours is a bib under the chin. The hilt stands straight up behind his head there; ours lies slanting.
  Needs a wider ring of scarf (model) - not a pose matter.
- [ ] **Face-off**: 1996's near shoulder is a great ball under the vest and the fist with its blue cuff hangs
  below it; ours is a long forearm pointing right. The vest should cover both shoulders (ours leaves the
  deltoids bare - also seen in mutant-up as olive lumps at both sides).
- [ ] **Mutant chest**: no drawn pectorals/abs lines in the close shot, a straight dark seam down the middle.
- [ ] **Roar**: 1996's mouth is a tall oval narrower than the yellow; ours a wide box. Head could be bigger.
- [ ] **Sword draw**: 1996's open hand is far bigger, palm to us with the fingers up, and hides the blade; the
  hilt is wrapped red-black with an orange guard. Ours: hand flat, pointing right, plain black hilt.
- [ ] **Laugh/cut**: 1996's vest covers the trunk (only the abs show in its opening) and the cut is a red ring
  round the shoulder with a fan of blood; ours has a small vest and a thin red line.
- [ ] **Severed head**: looks down past us where 1996's looks up-left; hollow under the jaw shows; a small
  dark spike is left at the mouth corner.
- [ ] **Landing**: lying flat he is half as big again as drawn.
- [ ] **End**: remains in the foreground are pale lumps where 1996 has a big red pool; ninja a little bigger.
- [ ] **Stand**: a blue pipe lies bright in the foreground (1996: a drain mouth at the left edge, dark).

Watched playing: the whole demo once from the start screen in headless Chrome with music (`/tmp/n3d/full.mjs`):
no page errors, scenes and credits pages arrive in time, the last page stands after the tune. That run checks
that it plays, not how the motion looks - cloth, the stride's turn and the kid's leaps are still judged from
the 5 fps sheets only.

## Round 5 (user: "The clouds in wasteland looked better before and the Ninja2 logo that zoomed also looked better before. Lets revert those and note down not to change those anymore. But continue sweeping and get everything accurate.")

- [x] Intro clouds back to the marched storm; logo back to lit and glossy at full size; both listed under
  DO NOT CHANGE at the top of this file and marked in `opening.ts`.
- [~] **Measuring by program** (new): `tools/compare/boxes.ts <scene> <who> [group]` prints, moment by moment, the
  box of the 1996 sprite on the screen beside our figure's joints projected to the same 320x256, and how far
  ours is off. Caveats found: a sprite's box includes sword, scarf and raised hands; a sprite holding two
  figures must be boxed by colour instead (done by hand for the two chases, see below).
- [~] **Street chase (50.5-56.1)** re-measured picture by picture: the mutant comes up from behind the mound
  hunched and facing us (clip `loom`, pictures 32-37) where and when the sprite does - he was 40 px left, late
  and running with arms wide; lunges 38-41; the kid's leaps are the full 0.8 m (were cut to 0.3: 20 rows low).
  STILL OFF: 1996's mutant is taller and narrower (a column of back with the helmet in it); ours is a wide
  yoke of shoulders. Kid's flame is yellow where 1996 has orange (#ff9f00 - through paint.py it comes out
  #ffca00, which is what we have: the difference is the lilac street light on it, not the paint).
- [~] **Alley chase (56.1-59)**: the kid bounds - a leap every five pictures, 0.8 m, one stride to a leap (the
  sprite's top rises 20 rows at pictures 1, 6, 11, 16, 21). Was a level run.
- [~] **Caught**: kid a quarter bigger and higher, mutant's shoulder bigger, as boxed against aSEQ5.
- [~] **Mutant-up (106.3-108)**: wider lens from lower: chest down to the belly in the picture.
- [~] **Jump (81.5-83.1)**: ninja a fifth bigger (crown row 77, soles row 207).
- [~] **Air (83.1-92.5)**: back in the middle-left where the sprite is (I had pushed him 40 px too far left).
- [~] **Hands** in the open-end shots lifted towards 1996's orange-pink (`skinAdd`).
- Fog walk (128.6-139.3) checked by boxes.ts: within 2-7 px of the sprite all the way; nothing changed.
- STILL OPEN from before, untouched this round: charge hood (model), vest over the shoulders, chest lines,
  roar mouth, sword-draw hand and hilt, laugh/cut vest and blood, alley wall blocks, street far city, kid
  profile in the chase, startled profile, legs shot (mutant should stand in the doorway facing us).

## Round 6 (user): "things are still not quite right, but getting better"
- [~] **Shading on buildings and ground is not quite right** - run another iteration on every set. Done so far
  (stills, side by side, colours counted):
  - *All places*: a place keeps its painted colours - only 35 % of the light's own colour goes on it
    (`Toon.hue`). With all of it the blue night took the red out of every dark wall: teal stone, which 1996
    never has. And `toonkit.mottle` is clamped between its dark and light tone: its streaks ran far below the
    dark one and gave the walls green camouflage blotches.
  - *Alley chase*: the left building's face light stone and a third of the picture wide (was a black slab);
    no left wall there (`not_chase_wall`); the roof in front dark navy.
  - *Legs / stand*: the lit buttress of dressed stone at the right (`only_legs_buttress`), the dark wall run on
    at the left in the stand shot (`only_stand_wall`, light pillar out: `not_chase_not_stand_pillar`). The
    camera and he a metre to the right, a little further back: the lit doorway with mutant and kid is in the gap
    between his legs (was hidden behind a leg). `Sets.use` takes several `not_` in one name.
  - *Street*: the road is one smooth skin (as separate flat squares the hills were a chequerboard), its paint
    soft (was blotched); the sky is the counted #00183c (showed #0c2858: it is the fog's colour that shows).
  - *Tower*: he stands on the open blue ground of the painting (#1c2444), not on a wall over a black one; at his
    feet the camera looks down (ground to the far small cars), at his head up (houses behind him to the foot of
    the picture); haze thinner, houses darker; his colours counted (#140828).
  - *End of the alley*: lit from beyond the pillars (low moon), cloud over the ruins pale; in the last scene
    blood up both pillars (`Effects.splats`) and one great pool.
  STILL OFF: alley end wall and side walls have no drawn stone blocks, pipes or cracks; the ground at the open
  end is lighter than 1996's; street: tenement a black mass (1996: violet with drawn floors), far city plain,
  no lit mounds at the lower left; tower ground soft blotches (1996 fine speckle), houses lack the drawn
  windows' density; set pieces still throw no visible shadows of their own shape.
- [~] **Kid's head is wrong**: measured again on aSEQ5_MKID - face 23 px, shoulders 33, hair 43. The SKULL had
  been made 36 cm wide (wider than the shoulders) to get the big-head look; it is the hair that is big. Now:
  `HEAD_K 1.65`, width 1.1 (skull 28 cm), the head's middle further up its bone (`HEAD_AT 0.55`: chin on the
  collar, not sunk in the chest), softer brow and jowl, mop 1.9 x the face. Height 1.42 m; shot scales raised
  to keep his size (chase 1.5-1.68, alley 1.3, dead 0.84). Checked in the viewer (front, side, bust, lie) and
  in caught / chase / legs / end stills. STILL OFF: in the street chase he stands too upright and turns his
  face to us (1996: profile, leaning far into the run); mouth corners show dark specks close up.
- [~] **Ninja flying up (jump/air)**: the air shot multiplied his colours by 1.9-2.1 and lit him 2.4: one bright
  blue all over. Counted on aSEQ11: half #000030, half #082060. Now cast 1.5/1.5/1.7, fill 1.7 - the same navy
  as the moment before in the alley. Stills at 84, 89.5, 91.5.
- [~] **Mutant in the street chase**: new clip `bound` (pictures 33-37): hunched, compact, the arms hanging in
  front with the gauntlets together, feet clear of the ground; `lunge` a hunched ball at thirty degrees
  instead of lying level; a fifth smaller. STILL OFF: shoulders still broader than drawn, head small; in the
  two chases 1996 draws his vest navy blue (#002b4f), elsewhere violet (#1b1737) - ours is always violet.
- [~] **Mutant's vest** bigger and out over the inner third of the shoulders (aSEQ13, aSEQ15, aSEQ21_LAUGH).
- Nothing of round 6 has been watched playing yet: stills and counted colours only.
- [x] **End scene: the kid must use the `lie` animation** (user): the shot asked for `lie` with a time step of 0,
  so the blend from `cower` never moved when the demo played through (seeking to the scene hid it). Now in at
  once. Played from 80 s into the end scene in headless Chrome: eyelids shut, head on the ground.
- Book (`docs/frames/`) remade for 0-144 s after round 6.

## The monkeys' floor (user)
- [x] Eleven of DiMaga's team to play, Jan among the villains; Sigurd with leather, chains and coffee mugs to throw.
- [x] A second floor on the start screen with the DiMaga sign turning in the middle; both floors endless under a lamp and its cone.
- Checked: bots won all four levels with Sigurd, Kim, Jack and Chester; the chase with Jan behind; menus by simulated controller; 60 pictures a second; the demo's stills unchanged.
- OPEN: the monkeys borrow Sean's cries (each at a pitch of his own); nobody has listened to the new sounds yet (mug, coffee).
