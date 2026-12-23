import { DynamicTexture, Texture, type Scene } from '@babylonjs/core';

const cache = new WeakMap<Scene, Map<string, unknown>>();
/** Make something once per scene */
export function once<T>(scene: Scene, key: string, make: () => T): T {
  let m = cache.get(scene);
  if (!m) cache.set(scene, (m = new Map()));
  if (!m.has(key)) m.set(key, make());
  return m.get(key) as T;
}

/** Soft round particle texture */
export function dotTexture(scene: Scene): Texture {
  return once(scene, 'dot', () => {
    const t = new DynamicTexture('dot', 64, scene, false);
    const ctx = t.getContext() as CanvasRenderingContext2D;
    const g = ctx.createRadialGradient(32, 32, 0, 32, 32, 32);
    g.addColorStop(0, 'rgba(255,255,255,1)');
    g.addColorStop(0.35, 'rgba(255,255,255,0.6)');
    g.addColorStop(1, 'rgba(255,255,255,0)');
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, 64, 64);
    t.update();
    t.hasAlpha = true;
    return t;
  });
}

/** Thin streak texture for sparks */
export function sparkTexture(scene: Scene): Texture {
  return once(scene, 'spark', () => {
    const t = new DynamicTexture('spark', { width: 64, height: 16 }, scene, false);
    const ctx = t.getContext() as CanvasRenderingContext2D;
    const g = ctx.createLinearGradient(0, 0, 64, 0);
    g.addColorStop(0, 'rgba(255,255,255,0)');
    g.addColorStop(0.7, 'rgba(255,255,255,1)');
    g.addColorStop(1, 'rgba(255,255,255,0)');
    ctx.fillStyle = g;
    ctx.fillRect(0, 6, 64, 4);
    t.update();
    t.hasAlpha = true;
    return t;
  });
}
