import type { Fighter } from './player.ts';
import { isMonkey, MATES } from './team.ts';

const esc = (s: string): string => s.replace(/&/g, '&amp;').replace(/</g, '&lt;');

const CAMERA: [string, string][] = [
  ['← →', 'turn the camera; the mouse does too'],
  ['↑ ↓', 'camera nearer, farther'],
  ['V', 'camera behind him'],
  ['M', 'map'],
  ['P or Esc', 'pause'],
];
/** What every key does; `run`: in the chase */
export function keyRows(who: Fighter | 'kid', run = false): [string, string][] {
  if (run || who === 'kid') return [
    ['A D or ← →', 'one lane to the side'],
    ['W, ↑ or Space', 'jump'],
    ['S, ↓ or C', 'slide under it; in the air: down at once'],
    ['V, held', 'look back'],
    ['P or Esc', 'pause'],
  ];
  if (who === 'mutant') return [
    ['W A S D', 'walk; with Shift: run'],
    ['Space', 'jump; hold to climb'],
    ['F or J', 'strike, three in a row; hands full: throw'],
    ['E or O', 'pick up or put down; roar at the kid, go through a gate'],
    ['R or K', 'ward off with both arms'],
    ['C or L', 'make the ground jump (half the yellow bar)'],
    ['G or H', 'leap at them, and come down hard'],
    ['Q or I', 'lunge'],
    ...CAMERA,
  ];
  if (isMonkey(who)) return [
    ['W A S D', 'walk; with Shift: run'],
    ['Space', 'jump high; hold to climb'],
    ['F or J', 'punch, three in a row; hands full: throw'],
    ['R or K', MATES[who].boomerang ? `throw the ${MATES[who].many.replace(/s$/, '')}: it comes back, so wait for it; hold to throw harder` : `throw ${MATES[who].many}; hold to draw back and throw harder`],
    ['C or L', `whirl round and throw ${MATES[who].many} at everybody (half the green bar)${MATES[who].boomerang ? ': all of them come back' : ''}`],
    ['E or O', 'pick up or put down; help the kid, go through a gate'],
    ['Q or I', 'dash'],
    ...CAMERA,
  ];
  const ninja = who === 'ninja';
  return [
    ['W A S D', 'walk; with Shift: run'],
    ['Space', ninja ? 'jump, twice in the air; hold to climb' : 'jump high; hold to climb'],
    ['F or J', 'strike, three in a row; without the sword: punch; hands full: throw'],
    ['X or U', 'put the sword away, or draw it'],
    ['E or O', 'pick up or put down (sword away); help the kid, go through a gate'],
    ['R or K', ninja ? 'ward off; at the last moment: turn the blow back' : 'throw the blade, hold to charge it; without the sword: ward off'],
    ['C or L', ninja ? 'cut through all of them (half the blue bar)' : 'storm round you (half the pink bar)'],
    ...(ninja ? [['G or H', 'shoot up into the air, and come down hard'] as [string, string]] : []),
    ['Q or I', 'dash'],
    ...CAMERA,
  ];
}

interface Label { at: [number, number]; via: [number, number][]; text: [number, number]; side: 'start' | 'end'; key: string; what: string; more?: string }

/** An Xbox controller, with what each button does written beside it */
export function padDrawing(who: Fighter | 'kid', run = false): string {
  const ninja = who === 'ninja';
  const mutant = who === 'mutant';
  const mate = isMonkey(who) ? MATES[who] : null;
  const labels: Label[] = run || who === 'kid' ? [
    { at: [352, 122], via: [[270, 96]], text: [240, 92], side: 'end', key: 'LT', what: 'Look back', more: 'while it is held' },
    { at: [328, 240], via: [[270, 240]], text: [240, 236], side: 'end', key: 'Left stick', what: 'Left, right: change lanes', more: 'up: jump; down: slide' },
    { at: [402, 318], via: [[345, 326], [270, 326]], text: [240, 322], side: 'end', key: 'D-pad', what: 'The same' },
    { at: [683, 243], via: [[730, 242]], text: [760, 238], side: 'start', key: 'B or X', what: 'Slide', more: 'in the air: down at once' },
    { at: [652, 279], via: [[690, 326], [730, 326]], text: [760, 322], side: 'start', key: 'A', what: 'Jump' },
    { at: [532, 226], via: [[532, 76]], text: [524, 62], side: 'start', key: 'Menu', what: 'Pause' },
  ] : [
    { at: [352, 122], via: [[270, 96]], text: [240, 92], side: 'end', key: 'LT', what: mate ? `Throw ${mate.many}` : ninja || mutant ? 'Ward off' : 'Throw the blade', more: mate ? 'hold: throw harder' : mutant ? undefined : ninja ? 'at the last moment: turn it back' : 'hold to charge; no sword: ward off' },
    { at: [345, 160], via: [[270, 166]], text: [240, 162], side: 'end', key: 'LB', what: ninja ? 'Shoot up' : mutant ? 'Leap at them' : 'Not used', more: ninja || mutant ? 'and come down hard' : undefined },
    { at: [328, 240], via: [[270, 240]], text: [240, 236], side: 'end', key: 'Left stick', what: 'Walk', more: 'pushed all the way: run' },
    { at: [402, 318], via: [[345, 326], [270, 326]], text: [240, 322], side: 'end', key: 'D-pad', what: 'Camera nearer, farther', more: 'left, right: turn it' },
    { at: [648, 122], via: [[730, 96]], text: [760, 92], side: 'start', key: 'RT', what: mate ? 'Whirl and throw them all' : ninja ? 'Cut through them all' : mutant ? 'The ground jumps' : 'Storm', more: mate ? 'takes half the green bar' : mutant ? 'takes half the yellow bar' : ninja ? 'takes half the blue bar' : 'takes half the pink bar' },
    { at: [655, 160], via: [[730, 156]], text: [760, 152], side: 'start', key: 'RB', what: 'Dash' },
    { at: [654, 210], via: [[730, 206]], text: [760, 202], side: 'start', key: 'Y', what: mutant || mate ? 'Not used' : 'Sword away, or drawn' },
    { at: [683, 243], via: [[730, 262]], text: [760, 258], side: 'start', key: 'B', what: 'Pick up, put down', more: 'the kid, the gates' },
    { at: [652, 279], via: [[690, 326], [730, 326]], text: [760, 322], side: 'start', key: 'A', what: 'Jump', more: ninja ? 'twice in the air; hold to climb' : 'hold to climb' },
    { at: [612, 254], via: [[612, 470]], text: [600, 494], side: 'start', key: 'X', what: mate ? 'Punch' : 'Strike', more: mutant || mate ? 'three in a row; hands full: throw' : 'sword away: punch; hands full: throw' },
    { at: [570, 346], via: [[570, 470]], text: [582, 494], side: 'end', key: 'Right stick', what: 'Turn the camera', more: 'pressed: behind him' },
    { at: [468, 226], via: [[468, 76]], text: [476, 62], side: 'end', key: 'View', what: 'Map' },
    { at: [532, 226], via: [[532, 76]], text: [524, 62], side: 'start', key: 'Menu', what: 'Pause' },
  ];
  const face = (x: number, y: number, c: string, t: string): string => `<circle cx="${x}" cy="${y}" r="14" fill="#15131f" stroke="${c}" stroke-width="2.5"/><text x="${x}" y="${y + 5.5}" text-anchor="middle" fill="${c}" font-size="16" font-weight="800">${t}</text>`;
  const stick = (x: number, y: number): string => `<circle cx="${x}" cy="${y}" r="33" fill="#0d0b15" stroke="#4c4868" stroke-width="2"/><circle cx="${x}" cy="${y}" r="22" fill="#2b2840" stroke="#6b6690" stroke-width="2"/>`;
  return `<svg class="pad" viewBox="0 0 1000 530" role="img" aria-label="Xbox controller: ${esc(labels.map((l) => `${l.key}: ${l.what}`).join('; '))}">
<path d="M330 142 C330 112 345 100 372 100 C392 100 402 112 404 142 Z M670 142 C670 112 655 100 628 100 C608 100 598 112 596 142 Z" fill="#2b2840" stroke="#6b6690" stroke-width="2"/>
<path d="M312 178 C322 152 350 144 380 144 L440 150 L444 176 Z M688 178 C678 152 650 144 620 144 L560 150 L556 176 Z" fill="#3a3656" stroke="#6b6690" stroke-width="2"/>
<path d="M360 170 C400 158 440 166 460 176 L540 176 C560 166 600 158 640 170 C692 186 718 262 738 360 C750 430 722 462 690 455 C652 446 640 394 600 386 L400 386 C360 394 348 446 310 455 C278 462 250 430 262 360 C282 262 308 186 360 170 Z" fill="#1d1a2b" stroke="#8d88b8" stroke-width="2.5"/>
${stick(360, 240)}${stick(570, 315)}
<path d="M421 288 h18 v18 h18 v18 h-18 v18 h-18 v-18 h-18 v-18 h18 Z" fill="#2b2840" stroke="#6b6690" stroke-width="2" stroke-linejoin="round"/>
<circle cx="468" cy="236" r="10" fill="#2b2840" stroke="#6b6690" stroke-width="2"/><circle cx="532" cy="236" r="10" fill="#2b2840" stroke="#6b6690" stroke-width="2"/>
<circle cx="500" cy="204" r="15" fill="#0d0b15" stroke="#dfe6f4" stroke-width="2"/><path d="M492 196 L508 212 M508 196 L492 212" stroke="#dfe6f4" stroke-width="2.5"/>
${face(640, 210, '#ffd23c', 'Y')}${face(612, 240, '#4aa0ff', 'X')}${face(668, 240, '#ff5548', 'B')}${face(640, 268, '#62d64a', 'A')}
${labels.map((l) => `<polyline points="${[l.at, ...l.via].map((p) => p.join(',')).join(' ')}" fill="none" stroke="#dfe6f4" stroke-opacity="0.65" stroke-width="1.5"/><circle cx="${l.at[0]}" cy="${l.at[1]}" r="2.6" fill="#fff"/>
<text x="${l.text[0]}" y="${l.text[1]}" text-anchor="${l.side}" font-size="17" font-weight="700" fill="#fff"><tspan fill="#ff58c8">${esc(l.key)}</tspan>  ${esc(l.what)}${l.more ? `<tspan x="${l.text[0]}" dy="19" font-size="14" font-weight="500" fill="#b9c2d8">${esc(l.more)}</tspan>` : ''}</text>`).join('\n')}
</svg>`;
}
