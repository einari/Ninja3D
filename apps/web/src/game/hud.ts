import type { Game } from './game.ts';
import { Nav } from './nav.ts';
import { isMonkey } from './team.ts';
import { LEAD, NAME, type Runner } from './runner.ts';

const $ = <T extends Element>(s: string): T => document.querySelector<T>(s)!;
export const TITLES: Record<string, { title: string; about: string }> = {
  alleys: { title: 'Year 2035', about: 'The wet alleys, the Wildhorse and the wrecks.' },
  eastcity: { title: 'East City', about: 'Pink dusk over the cobbles and the shrine. Scotty waits with his club.' },
  rooftops: { title: 'Rooftops', about: 'Slates, boilers and planks high over the city. A rival waits.' },
  swamp: { title: 'Palace swamp', about: 'Mud, boardwalks and the tree houses. Rastaman waits.' },
  chase: { title: 'The chase', about: 'Run for it through the night of 2035.' },
  chase_east: { title: 'The chase: East City', about: 'Run for it over the cobbles at dusk.' },
};

/** Life, power, goals, the round map, and what is called out: plain HTML over the picture. */
export class Hud {
  private readonly root = $<HTMLElement>('#hud');
  private readonly life = $<HTMLElement>('.life i');
  private readonly lost = $<HTMLElement>('.life b');
  private readonly power = $<HTMLElement>('.power i');
  private readonly goals = $<HTMLElement>('#goals');
  private readonly bossBox = $<HTMLElement>('#boss');
  private readonly sayBox = $<HTMLElement>('#say');
  private readonly hintBox = $<HTMLElement>('#hint');
  private readonly wounds = $<HTMLElement>('#wounds');
  private readonly mapBox = $<HTMLCanvasElement>('#map');
  private readonly lines = $<SVGElement>('#lines');
  private chart?: HTMLCanvasElement;
  private nav?: Nav;
  private lostK = 1;
  private sayT = 0;
  private woundK = 0;
  private lineT = 0;
  private goalText = '';
  private hintText = '';
  private frames = 0;
  fps = 0;
  big = false;
  showFps = false;

  show(on: boolean): void {
    this.root.hidden = !on;
  }

  title(id: string): string {
    return TITLES[id]?.title ?? id;
  }

  say(text: string, big: boolean): void {
    this.sayBox.textContent = text;
    this.sayBox.className = big ? 'big' : '';
    this.sayT = big ? 3.2 : 0.8;
  }

  /** `[E]` in it is drawn as a key, or as a button of the controller */
  hint(text: string, pad = false): void {
    if (text + pad === this.hintText) return;
    this.hintText = text + pad;
    this.hintBox.replaceChildren(...text.split(/(\[\w+\])/).filter(Boolean).map((t) => {
      if (!t.startsWith('[')) return document.createTextNode(t);
      const k = document.createElement('kbd');
      k.textContent = t.slice(1, -1);
      if (pad) k.className = `xb ${k.textContent}`;
      return k;
    }));
  }

  /** From which side: the angle to the right of where one looks */
  wound(a: number): void {
    this.woundK = 1;
    this.wounds.innerHTML = `<i style="transform: rotate(${a}rad) translateY(-${Math.min(innerHeight * 0.3, 260)}px)"></i>`;
  }

  blink(): void {
    $<HTMLElement>('#blink').animate([{ opacity: 1 }, { opacity: 0 }], { duration: 600 });
  }

  /** The strokes of the ninja's great blow across the picture */
  slash(): void {
    const l = [[0, 72, 100, 24], [4, 18, 98, 62], [0, 46, 100, 50], [30, 100, 78, 0]];
    this.lines.innerHTML = l.map(([x0, y0, x1, y1]) => `<polygon points="${x0},${y0} ${(x0! + x1!) / 2},${(y0! + y1!) / 2 - 0.5} ${x1},${y1} ${(x0! + x1!) / 2},${(y0! + y1!) / 2 + 0.5}"/>`).join('');
    this.lineT = 0.55;
  }

  /** Draw the map of a place: every square one can walk to, lighter the higher it lies */
  map(nav: Nav): void {
    this.nav = nav;
    const c = (this.chart = document.createElement('canvas'));
    c.width = nav.w;
    c.height = nav.d;
    const g = c.getContext('2d')!, img = g.createImageData(nav.w, nav.d);
    let low = Infinity, high = -Infinity;
    const top = new Float32Array(nav.w * nav.d).fill(NaN);
    for (let i = 0; i < top.length; i++) for (let k = 0; k < Nav.LAYERS; k++) {
      const n = i * Nav.LAYERS + k;
      if (nav.reached(n)) { top[i] = nav.y[n]!; low = Math.min(low, top[i]!); high = Math.max(high, top[i]!); }
    }
    for (let i = 0; i < top.length; i++) {
      if (Number.isNaN(top[i]!)) continue;
      const k = (top[i]! - low) / Math.max(3, high - low);
      img.data.set([64 + 120 * k, 74 + 110 * k, 124 + 90 * k, 255], i * 4);
    }
    g.putImageData(img, 0, 0);
  }

  private drawMap(g: Game): void {
    const c = this.mapBox, x = c.getContext('2d')!, nav = this.nav, chart = this.chart;
    if (!nav || !chart) return;
    const S = this.big ? 700 : 180;
    if (c.width !== S) c.width = c.height = S;
    c.classList.toggle('big', this.big);
    x.setTransform(1, 0, 0, 1, 0, 0);
    x.clearRect(0, 0, S, S);
    const p = g.player.body.pos;
    const u = this.big ? S / Math.max(nav.w, nav.d) / Nav.SIZE : 2.6;
    x.translate(S / 2, S / 2);
    // (ahead is up: right of him lies towards -x when he looks along +z)
    if (!this.big) x.rotate(g.player.yaw - Math.PI);
    x.scale(u, u);
    const cx = this.big ? nav.x0 + (nav.w * Nav.SIZE) / 2 : p.x, cz = this.big ? nav.z0 + (nav.d * Nav.SIZE) / 2 : p.z;
    x.translate(-cx, -cz);
    x.imageSmoothingEnabled = false;
    x.drawImage(chart, nav.x0, nav.z0, nav.w * Nav.SIZE, nav.d * Nav.SIZE);
    const dot = (px: number, pz: number, r: number, col: string): void => {
      x.fillStyle = '#000';
      x.beginPath(); x.arc(px, pz, (r + 1.4) / u, 0, 7); x.fill();
      x.fillStyle = col;
      x.beginPath(); x.arc(px, pz, r / u, 0, 7); x.fill();
    };
    // what lies beyond the rim is shown on it
    const rim = (px: number, pz: number): [number, number] => {
      if (this.big) return [px, pz];
      const d = Math.hypot(px - p.x, pz - p.z), R = (S / 2 - 9) / u;
      return d > R ? [p.x + ((px - p.x) / d) * R, p.z + ((pz - p.z) / d) * R] : [px, pz];
    };
    for (const h of g.hearts) if (!h.taken) dot(h.at.x, h.at.z, 2, '#ff6a80');
    for (const t of g.gates) dot(...rim(t.at.x, t.at.z), 4, '#58a8ff');
    if (g.kid && !g.kid.saved) dot(...rim(g.kid.at.x, g.kid.at.z), 5, '#ffe23c');
    for (const f of g.foes) if (f.alive && (f.hunting || f === g.boss || this.big)) dot(...(f === g.boss ? rim(f.body.pos.x, f.body.pos.z) : [f.body.pos.x, f.body.pos.z] as [number, number]), f === g.boss ? 6 : 3, f === g.boss ? '#ff2ab0' : '#ff3020');
    x.translate(p.x, p.z);
    x.rotate(-g.player.facing);
    x.fillStyle = '#fff';
    x.strokeStyle = '#000';
    x.lineWidth = 1.5 / u;
    x.beginPath();
    x.moveTo(0, 7 / u); x.lineTo(5 / u, -5 / u); x.lineTo(-5 / u, -5 / u); x.closePath();
    x.fill(); x.stroke();
  }

  private readonly runBox = $<HTMLElement>('#run');
  private readonly sum = $<HTMLElement>('#run .sum');
  private readonly giftBox = $<HTMLElement>('#run .gifts');
  private readonly lead = $<HTMLElement>('#run .lead i');
  private readonly names = [...document.querySelectorAll<HTMLElement>('#run .lead span')];
  private sumText = '';
  private giftText = '';

  /** The fights, or the chase */
  running(on: boolean): void {
    this.root.classList.toggle('running', on);
    this.runBox.hidden = !on;
    this.hint('');
    this.wounds.style.opacity = '0';
  }

  /** The chase: points, metres, discs, how far ahead one is, what one carries */
  chase(r: Runner, dt: number): void {
    const sum = `<strong>${r.score}</strong><em>×${r.times}</em><br>${Math.floor(r.x)} m<br><b></b>${r.discs}`;
    if (sum !== this.sumText) this.sum.innerHTML = this.sumText = sum;
    const k = Math.max(0, Math.min(1, r.gap / LEAD.away)), away = r.gap >= LEAD.away;
    this.lead.style.transform = `scaleX(${k})`;
    this.lead.parentElement!.classList.toggle('close', r.gap < 5);
    this.names[0]!.textContent = NAME[r.by]!;
    this.names[1]!.textContent = away ? 'nowhere to be seen' : `${Math.max(0, r.gap).toFixed(0)} m behind`;
    const gifts = ([['magnet', 'Magnet'], ['shoes', 'Spring shoes'], ['lid', 'Dustbin lid'], ['star', 'Points twice']] as const).filter(([g]) => r.gifts[g] > 0).map(([g, n]) => `<div class="${g}">${n} <b>${Math.ceil(r.gifts[g])}</b></div>`).join('');
    if (gifts !== this.giftText) this.giftBox.innerHTML = this.giftText = gifts;
    this.common(dt);
  }

  private readonly cross = $<HTMLElement>('#cross');

  update(g: Game, dt: number): void {
    const p = g.player;
    this.root.classList.toggle('sean', p.who === 'sean');
    this.root.classList.toggle('mutant', p.who === 'mutant');
    this.root.classList.toggle('monkey', isMonkey(p.who));
    this.cross.hidden = p.charge <= 0;
    const h = Math.max(0, p.health / 100);
    this.life.style.transform = `scaleX(${h})`;
    this.lostK = Math.max(h, this.lostK - dt * 0.35);
    this.lost.style.transform = `scaleX(${this.lostK})`;
    this.power.style.transform = `scaleX(${p.meter / 100})`;
    this.power.parentElement!.classList.toggle('full', p.meter >= 50);
    const left = g.foes.filter((f) => f.alive && f !== g.boss).length;
    const goal = `<strong>${this.title(g.place.info.id)}</strong><br>${g.kid ? `<span class="${g.kid.saved ? 'done' : ''}">${p.who === 'mutant' ? 'Scare off the kid' : 'Find the kid'}</span><br>` : ''}<span class="${g.bossDone ? 'done' : ''}">Beat ${g.boss ? g.boss.def.title.replace(/^The/, 'the') : 'the boss'}</span><br>${left} about · ${g.kills} down · ${g.score}`;
    if (goal !== this.goalText) this.goals.innerHTML = this.goalText = goal;
    const b = g.boss;
    const near = !!b && b.alive && b.hunting;
    this.bossBox.hidden = !near;
    if (near) {
      this.bossBox.querySelector('span')!.textContent = b.def.title;
      this.bossBox.querySelector<HTMLElement>('i')!.style.transform = `scaleX(${Math.max(0, b.hp / b.maxHp)})`;
    }
    this.woundK = Math.max(0, this.woundK - dt * 1.6);
    this.wounds.style.opacity = String(Math.min(1, this.woundK + (h < 0.3 ? 0.35 + 0.12 * Math.sin(g.time * 5) : 0)));
    if (this.lineT > 0) {
      this.lineT -= dt;
      this.lines.style.opacity = String(Math.max(0, Math.min(1, this.lineT * 4)));
      if (this.lineT <= 0) this.lines.innerHTML = '';
    }
    if (this.frames % 2 === 0) this.drawMap(g);
    this.common(dt);
  }

  private common(dt: number): void {
    this.sayT = Math.max(0, this.sayT - dt);
    this.sayBox.style.opacity = String(Math.min(1, this.sayT * 3));
    this.frames++;
    const now = performance.now();
    if (now - this.fpsAt > 500) {
      this.fps = Math.round(((this.frames - this.fpsN) * 1000) / (now - this.fpsAt));
      this.fpsAt = now;
      this.fpsN = this.frames;
      $<HTMLElement>('#fps').textContent = this.showFps ? `${this.fps} fps` : '';
    }
  }
  private fpsAt = 0;
  private fpsN = 0;
}
