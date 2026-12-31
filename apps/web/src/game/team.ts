/** DiMaga's team, "the monkeys" (blender/characters/cast.py): eleven to play, and Jan, who is after them */
export const MONKEYS = ['eivind', 'jack', 'joachim', 'mikael', 'olepetter', 'kim', 'stein', 'einar', 'sigurd', 'roar', 'chester'] as const;
/** The FunCom floor: Badla and Che, built the same way (blender/characters/cast.py) */
export const FUNCOM = ['badla', 'che'] as const;
export const TEAM = [...MONKEYS, ...FUNCOM] as const;
export type Monkey = (typeof TEAM)[number];
export const isMonkey = (id: string): id is Monkey => (TEAM as readonly string[]).includes(id);

/** What they throw (toys.ts) */
export type Toy = 'mug' | 'floppy' | 'pencil' | 'cd' | 'phone' | 'case' | 'cucumber';
export interface Mate { name: string; text: string; toy: Toy; /** how it is called in the menus */ many: string; /** the pitch of his cries */ pitch: number; /** what he throws comes back, like a boomerang */ boomerang?: boolean; /** flies and a smell about him */ stinks?: boolean }

export const MATES: Record<Monkey, Mate> = {
  eivind: { name: 'Eivind', text: 'Programmer. Thin, sharp, and faster than his own code', toy: 'floppy', many: 'floppy disks', pitch: 1.12 },
  jack: { name: 'Jack', text: 'Producer. Has not seen where he is going since 1989', toy: 'phone', many: 'mobile phones', pitch: 0.95 },
  joachim: { name: 'Joachim', text: 'Graphic artist. Slept four hours this week. Do not ask', toy: 'pencil', many: 'pencils', pitch: 0.9 },
  mikael: { name: 'Mikael', text: 'Graphic artist. Draws one line. It is the right one', toy: 'pencil', many: 'pencils', pitch: 1.0 },
  olepetter: { name: 'Ole Petter', text: 'Graphic artist. The hair takes an hour. It is worth it', toy: 'pencil', many: 'pencils', pitch: 1.06 },
  kim: { name: 'Kim', text: 'Musician. Four channels are plenty', toy: 'cd', many: 'CDs', pitch: 1.03 },
  stein: { name: 'Stein', text: 'Programmer. It compiles. That is why he grins', toy: 'floppy', many: 'floppy disks', pitch: 0.98 },
  einar: { name: 'Einar', text: 'Programmer. Just one more small fix. He said that in 1996, too', toy: 'floppy', many: 'floppy disks', pitch: 0.94 },
  sigurd: { name: 'Sigurd', text: 'Hard rock, black leather, black coffee. Throws the mug. Duck', toy: 'mug', many: 'coffee mugs', pitch: 0.85 },
  roar: { name: 'Roar', text: 'Programmer. The hair arrives a second before he does', toy: 'floppy', many: 'floppy disks', pitch: 1.08 },
  badla: { name: 'Badla', text: 'FunCom. Style in leather. Throws his cucumber, and it comes back', toy: 'cucumber', many: 'cucumbers', pitch: 0.92, boomerang: true },
  che: { name: 'Che', text: 'FunCom. Laughs with all his teeth. Mind the flies, and the smell', toy: 'floppy', many: 'floppy disks', pitch: 0.82, stinks: true },
  chester: { name: 'Chester', text: 'Graphic artist. Has seen you coming. Was not impressed', toy: 'pencil', many: 'pencils', pitch: 0.88 },
};
