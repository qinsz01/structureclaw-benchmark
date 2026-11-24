import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import path from 'node:path';
import fs from 'node:fs';
export default defineConfig(({ mode }) => {
  const review = mode === 'human150';
  if (review && (!process.env.SCLAW_REVIEW_DATA_DIR || !process.env.SCLAW_REVIEW_DIST_DIR))
    throw Error('Explicit review data and output paths required');
  if (review) {
    const data = path.resolve(process.env.SCLAW_REVIEW_DATA_DIR!),
      out = path.resolve(process.env.SCLAW_REVIEW_DIST_DIR!),
      repo = path.resolve('..');
    if (
      out === '/' ||
      out === repo ||
      out.startsWith(repo + path.sep) ||
      out === data ||
      data.startsWith(out + path.sep)
    )
      throw Error('Review output must be outside source and cannot replace input data');
    const catalogue = JSON.parse(fs.readFileSync(path.join(data, 'catalogue.json'), 'utf8'));
    if (!catalogue.reviewerOnly || catalogue.cases.length !== 150)
      throw Error('Expected private 150-case review export');
  }
  return {
    base: './',
    plugins: [react()],
    publicDir: review ? process.env.SCLAW_REVIEW_DATA_DIR : 'public',
    server: { port: 4173, strictPort: true },
    preview: { port: 4173, strictPort: true },
    build: {
      ...(review ? { outDir: process.env.SCLAW_REVIEW_DIST_DIR, emptyOutDir: true } : {}),
      rollupOptions: {
        input: review ? { v3: 'v3/index.html' } : { main: 'index.html', v3: 'v3/index.html' },
        output: { manualChunks: { three: ['three', 'three/addons/controls/OrbitControls.js'] } },
      },
    },
  };
});
