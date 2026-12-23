import { resolve } from 'node:path';
import { defineConfig } from 'vite';

export default defineConfig({
  // Relative paths, so the build works under any sub path (GitHub Pages)
  base: './',
  // Characters, sets, logos and the original graphics file and music live in <repo>/assets
  publicDir: '../../assets',
  server: { port: 5190 },
  build: {
    target: 'es2022',
    chunkSizeWarningLimit: 6000,
    rollupOptions: {
      input: {
        demo: resolve(import.meta.dirname, 'index.html'),
        viewer: resolve(import.meta.dirname, 'viewer/index.html'),
        game: resolve(import.meta.dirname, 'game/index.html'),
        scrub: resolve(import.meta.dirname, 'scrub/index.html'),
      },
    },
  },
});
