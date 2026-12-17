import { resolve } from 'node:path';
import { defineConfig } from 'vite';

export default defineConfig({
  // Relative paths, so the build works under any sub path (GitHub Pages)
  base: './',
  // Exported characters, environments, stages and the original game data live in <repo>/assets
  publicDir: '../../assets',
  server: { port: 5180 },
  build: {
    target: 'es2022',
    chunkSizeWarningLimit: 6000,
    rollupOptions: {
      input: {
        game: resolve(import.meta.dirname, 'index.html'),
        viewer: resolve(import.meta.dirname, 'viewer/index.html'),
      },
    },
  },
});
