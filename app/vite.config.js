import { defineConfig } from 'vite';
import { fileURLToPath } from 'node:url';
import runBridge from './run-bridge.js';

// The house viewer is a static bundle in app/public/houses/ (architecture/build_viewer.py writes it). `npm run app`
// serves it with the run bridge (app/run-bridge.js): its Regenerate, Edit house data and Request generation buttons run
// the Python pipeline on this computer. `npm run app:build` copies it to dist-app/ for GitHub Pages.
export default defineConfig({
    root: fileURLToPath(new URL('.', import.meta.url)),
    base: './',
    server: { port: 5180, host: 'localhost', open: '/houses/' },
    plugins: [runBridge()],
    build: { outDir: '../dist-app', emptyOutDir: true, target: 'es2022' }
});
