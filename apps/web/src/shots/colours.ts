// The people's paints as each picture of 1996 has them, counted on the pictures (tools/compare/colours.py): the same paint
// stands in the alley as one colour, in the charge as another. `from` is the paint a figure is made with (C in
// blender/characters/<id>.py), `to` what it is on the screen in the light and `shade` in the shadow.
import type { Repaint } from '../render/toon.ts';

type Two = [string, string];
/** The ninja: suit, its lit planes, scarf and sash, bandages */
interface Ninja { suit: Two; lit: Two; red: Two; wrap: Two; gold?: Two; line?: string; steel?: Two; hi?: Two; grip?: Two; bind?: Two; mus?: Two; musHi?: Two; gap?: Two; sheath?: string }
const between = (a: string, b: string): string => '#' + [1, 3, 5].map((i) => Math.round((parseInt(a.slice(i, i + 2), 16) + parseInt(b.slice(i, i + 2), 16)) / 2).toString(16).padStart(2, '0')).join('');
const ninja = (c: Ninja): Repaint[] => [
  { from: '#000b40', to: c.suit[0], shade: c.suit[1] },
  { from: '#00164c', to: c.lit[0], shade: c.lit[1] },
  // (the muscles of his back and what is between them: `BACK_LIT` in blender/characters/ninja.py)
  { from: '#10104c', to: (c.mus ?? c.suit)[0], shade: (c.mus ?? c.suit)[1] },
  { from: '#1c2460', to: c.musHi?.[0] ?? between(c.suit[0], c.lit[0]), shade: c.musHi?.[1] ?? c.suit[1] },
  ...(c.sheath ? ['#0a1444', '#02041a'].map((from) => ({ from, to: c.sheath!, shade: c.sheath! })) : []),
  { from: '#000a26', to: c.gap?.[0] ?? between(c.suit[0], c.suit[1]), shade: c.gap?.[1] ?? c.suit[1] },
  { from: '#4a2468', to: (c.hi ?? c.lit)[0], shade: (c.hi ?? c.lit)[1] },
  { from: '#7c0404', to: c.red[0], shade: c.red[1] },
  { from: '#985842', to: c.wrap[0], shade: c.wrap[1] },
  { from: '#c06a14', to: (c.gold ?? ['#862c00', '#4d1c0c'])[0], shade: (c.gold ?? ['', '#4d1c0c'])[1] },
  { from: '#0a0a1c', to: (c.grip ?? ['#080818', '#040410'])[0], shade: (c.grip ?? ['', '#040410'])[1] },
  { from: '#9c1c0c', to: (c.bind ?? c.red)[0], shade: (c.bind ?? c.red)[1] },
  { from: '#e8180a', to: '#c40400', shade: '#b00000' },
  { from: '#00000c', to: c.line ?? '#000008', shade: c.line ?? '#000008' },
];

export const NINJA = {
  /** aSEQ1_NINJA: over the city, in two purples that go to black in the shade; only the scarf and the sash red */
  intro: ninja({ suit: ['#210726', '#04000a'], lit: ['#29102d', '#0a0010'], hi: ['#29102d', '#0e0014'], musHi: ['#2c1230', '#0a0010'], gap: ['#08000b', '#020004'],
    red: ['#450000', '#1c0000'], wrap: ['#000000', '#000000'], sheath: '#000000', gold: ['#000000', '#000000'], grip: ['#000000', '#000000'], bind: ['#450000', '#200000'], line: '#000000' }),
  /** aSEQ9, aSEQ12, aSEQ22: at the open end of the alley */
  alley: ninja({ suit: ['#000434', '#00001c'], lit: ['#08164a', '#000434'], red: ['#5d0000', '#340000'], wrap: ['#754138', '#61342c'] }),
  /** aSEQ11: in the air, over the clouds */
  air: ninja({ suit: ['#000434', '#00001c'], lit: ['#042055', '#000434'], red: ['#5d0000', '#340000'], wrap: ['#754138', '#61342c'] }),
  /** aSEQ14, aSEQ16, gSEQ18: the charge and the draw, all in purple */
  charge: ninja({ suit: ['#1c0424', '#120018'], lit: ['#281438', '#1c0424'], red: ['#450000', '#300000'], wrap: ['#594541', '#493028'], line: '#080014' }),
  /** aSEQ7: arms crossed before the city */
  tower: ninja({ suit: ['#00001c', '#000014'], lit: ['#140828', '#00001c'], hi: ['#160a2a', '#0c0420'], red: ['#3c0414', '#2c000c'], bind: ['#04041c', '#020214'], wrap: ['#4a2626', '#3a1616'], gold: ['#04041c', '#020214'], grip: ['#04041c', '#020214'], line: '#000004' }),
  /** aSEQ6_LEGS */
  legs: ninja({ suit: ['#20142c', '#1c1128'], lit: ['#20142c', '#1c1128'], red: ['#410818', '#300410'], wrap: ['#20142c', '#160c20'] }),
  /** gSEQ20_STAND: his back to us, the sword raised */
  stand: ninja({ suit: ['#080c3c', '#00041c'], lit: ['#0c1c50', '#080c3c'], red: ['#510808', '#3c0808'], wrap: ['#693c34', '#493024'] }),
  /** aSEQ8: from above, his hands grey-green in the night */
  turn: ninja({ suit: ['#00001c', '#00000c'], lit: ['#0a0e34', '#00001c'], red: ['#3c0c18', '#260410'], wrap: ['#455d45', '#383c41'], gold: ['#240c10', '#100408'] }),
};

/** The mutant: skin, helmet, its yellow, vest and its bands, gloves, trousers, shoes */
interface Mutant { skin: Two; hood?: Two; yellow?: Two; vest: Two; band?: Two; glove: Two; pants: Two; shoe: Two }
const mutant = (c: Mutant): Repaint[] => {
  const hood = c.hood ?? ['#005a92', '#002a58'], yellow = c.yellow ?? ['#e2e200', '#b87400'], band = c.band ?? c.vest;
  return [
    { from: '#8a9040', to: c.skin[0], shade: c.skin[1] },
    { from: '#686414', to: c.skin[1], shade: c.skin[1] },
    { from: '#463700', to: c.skin[1], shade: c.skin[1] },
    { from: '#e2e200', to: yellow[0], shade: yellow[1] },
    { from: '#b87400', to: yellow[1], shade: yellow[1] },
    { from: '#005a92', to: hood[0], shade: hood[1] },
    { from: '#002a58', to: hood[1], shade: hood[1] },
    { from: '#1a1840', to: c.vest[0], shade: c.vest[1] },
    { from: '#260a30', to: band[0], shade: band[1] },
    { from: '#4a525c', to: c.glove[0], shade: c.glove[1] },
    { from: '#353446', to: c.glove[1], shade: c.glove[1] },
    { from: '#04182e', to: c.pants[0], shade: c.pants[1] },
    { from: '#74400e', to: c.shoe[0], shade: c.shoe[1] },
    { from: '#000000', to: '#000004', shade: '#000004' },
    // (the teeth are nearest the skin of all these: a colour of their own, or they go brown with it)
    { from: '#a0ac80', to: '#8a9a7c', shade: '#4c5848' },
    { from: '#4c5438', to: '#304541', shade: '#304541' },
  ];
};

export const MUTANT = {
  /** aSEQ3_CHASE, far off beside the wreck: his vest a clear blue there, all else as near by */
  far: mutant({ skin: ['#827d3c', '#4d2c00'], vest: ['#000079', '#000050'], band: ['#000060', '#000040'], glove: ['#304961', '#1c3048'], pants: ['#000428', '#000014'], shoe: ['#4d2c00', '#301a00'], hood: ['#004975', '#00284d'], yellow: ['#c89600', '#805c00'] }),
  /** aSEQ3_CHASE, once he is up on our hill: the vest the blue of the night, no violet in it */
  chase: mutant({ skin: ['#827d3c', '#3c3400'], vest: ['#00284d', '#000c30'], band: ['#00203f', '#000a28'], glove: ['#304961', '#14283c'], pants: ['#042045', '#000c30'], shoe: ['#4d2c00', '#301a00'], hood: ['#004975', '#00284d'], yellow: ['#d09000', '#805c00'] }),
  /** gSEQ5: over our shoulder, his arm at the kid */
  caught: mutant({ skin: ['#828230', '#344100'], vest: ['#002038', '#001428'], glove: ['#49515d', '#283034'], pants: ['#00262a', '#001c20'], shoe: ['#633300', '#371700'] }),
  /** gSEQ6: far off, bent under the lamp */
  legs: mutant({ skin: ['#ba9200', '#5d3c04'], vest: ['#242c49', '#0c1020'], glove: ['#554d34', '#41281c'], pants: ['#20142c', '#0c0814'], shoe: ['#5d3c04', '#381c10'] }),
  /** aSEQ8: from above, by the door */
  turn: mutant({ skin: ['#9b6b1f', '#332f17'], vest: ['#0f173b', '#000b1f'], glove: ['#4b576b', '#1f2b37'], pants: ['#000f1b', '#000004'], shoe: ['#633300', '#371700'] }),
  /** gSEQ22_LAYER1: what is left of him: arms and gloves the pale violet of the fog, the boot orange, the trouser near black */
  fog: mutant({ skin: ['#57475f', '#272b47'], vest: ['#0f1323', '#0b0b2b'], glove: ['#57475f', '#272b47'], pants: ['#0f1323', '#0b0b2b'], shoe: ['#632b00', '#3b1700'], hood: ['#272b47', '#0f1323'] }),
  /** aSEQ13 to aSEQ17, the fight: olive that goes to brown, the vest deep violet with a purple band */
  fight: mutant({ skin: ['#8a9241', '#554100'], vest: ['#181434', '#100414'], band: ['#1c0024', '#100020'], glove: ['#414955', '#282441'], pants: ['#00142c', '#000414'], shoe: ['#6d4100', '#412000'] }),
  /** aSEQ21, the laugh and the cuts: the same, but its shade a deep olive */
  laugh: mutant({ skin: ['#8a9241', '#414500'], vest: ['#181434', '#100414'], band: ['#1c0024', '#100020'], glove: ['#414955', '#282441'], pants: ['#00142c', '#000414'], shoe: ['#6d4100', '#412000'] }),
  /** The head comes off: yellower, the vest blue */
  head: mutant({ skin: ['#79611c', '#594100'], vest: ['#002045', '#000d28'], glove: ['#414955', '#282441'], pants: ['#00142c', '#000414'], shoe: ['#6d4100', '#412000'], yellow: ['#dfcb00', '#a06c00'] }),
  /** gSEQ20_STAND: before the fence, half in the lamp */
  stand: mutant({ skin: ['#455d45', '#303c08'], vest: ['#080c3c', '#08081c'], glove: ['#383c41', '#1c1c2c'], pants: ['#1c1c2c', '#0c0c18'], shoe: ['#493024', '#381c10'], yellow: ['#c0b400', '#8a5c00'] }),
};
