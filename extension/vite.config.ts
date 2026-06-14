// This config emits an MV3 extension from two entries:
//  - background ( a TS file -> one background.js) : Chrom runs it headless, noDOM,
//    declared `type: "module"` so it can use ESM `imports`s.
//  - sidepanel (and HTML page-> bundled assets) : the panel is a real rendered web page, so its entry is HTML that Vite processes.
//    closeBundle() then lays files out for Chrome: manifest at the root, panel HTML flatted to dist/sidepanel.html so manifest `default_path` resolves.

import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import tailwind from '@tailwindcss/vite';
import { resolve, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { cpSync, existsSync, renameSync, rmSync } from 'node:fs';

const __dirname = dirname(fileURLToPath(import.meta.url));

export default defineConfig({
  plugins: [
    react(),
    tailwind(),
    {
      name: 'extension-bundle',
      // closeBundle runs AFTER Vite finishes writing dist/. We use it to lay the
      // files out the way Chrome's MV3 loader expects them.
      closeBundle() {
        // 1. manifest must sit at dist/ root, next to background.js
        cpSync(resolve(__dirname, 'manifest.json'), resolve(__dirname, 'dist/manifest.json'));
        // 2. icons are optional in Phase 0 — copy only if the folder exists
        const icons = resolve(__dirname, 'icons');
        if (existsSync(icons)) cpSync(icons, resolve(__dirname, 'dist/icons'), { recursive: true });
        // 2b. bundled sound clips → dist/clips so the side panel can chrome.runtime.getURL() them
        const clips = resolve(__dirname, 'clips');
        if (existsSync(clips)) cpSync(clips, resolve(__dirname, 'dist/clips'), { recursive: true });
        // 3. Vite emits the panel at dist/src/sidepanel/sidepanel.html; flatten it
        //    to dist/sidepanel.html so the manifest's default_path resolves.
        const nested = resolve(__dirname, 'dist/src/sidepanel/sidepanel.html');
        const flat = resolve(__dirname, 'dist/sidepanel.html');
        if (existsSync(nested)) renameSync(nested, flat);
        const staleSrc = resolve(__dirname, 'dist/src');
        if (existsSync(staleSrc)) rmSync(staleSrc, { recursive: true, force: true });
      },
    },
  ],
  build: {
    outDir: 'dist',
    emptyOutDir: true,
    modulePreload: { polyfill: false },
    rollupOptions: {
      input: {
        // TWO entry points, two different shapes:
        background: resolve(__dirname, 'src/background/index.ts'),     // a JS file
        sidepanel: resolve(__dirname, 'src/sidepanel/sidepanel.html'), // an HTML page
        content: resolve(__dirname, 'src/content/index.ts'),
      },
      output: {
        // background must be a single, predictably-named file the manifest points at
        entryFileNames: (chunk) =>
          chunk.name === 'background' ? 'background.js'
            : chunk.name === 'content' ? 'content.js'
              : 'assets/[name]-[hash].js',
        chunkFileNames: 'assets/[name]-[hash].js',
        assetFileNames: 'assets/[name]-[hash][extname]',
        format: 'es',
      },
      preserveEntrySignatures: 'strict',
    },
    target: 'esnext',
    minify: false, // readable output while you learn; flip to true for a "real" build
  },
});