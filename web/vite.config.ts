import { defineConfig } from 'vite';
import { cpSync, mkdirSync } from 'node:fs';

export default defineConfig({
  base: './',
  build: { target: 'es2022', sourcemap: false, chunkSizeWarningLimit: 300, copyPublicDir: false, license: true },
  plugins: [{
    name: 'current-frozen-export', apply: 'build',
    closeBundle() {
      // Retain development parents locally; ship only the selected immutable export.
      mkdirSync(new URL('./dist/research/', import.meta.url), { recursive: true });
      cpSync(new URL('./public/research/phase09-v2/', import.meta.url), new URL('./dist/research/phase09-v2/', import.meta.url), { recursive: true });
      cpSync(new URL('./public/mark.svg', import.meta.url), new URL('./dist/mark.svg', import.meta.url));
    },
  }],
  server: { host: '127.0.0.1', strictPort: true },
  preview: { host: '127.0.0.1', strictPort: true },
});
