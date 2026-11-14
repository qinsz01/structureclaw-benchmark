import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
export default defineConfig({
  base: './',
  plugins: [react()],
  server: { port: 4173, strictPort: true },
  preview: { port: 4173, strictPort: true },
  build: {
    rollupOptions: {
      input: { main: 'index.html', v3: 'v3/index.html' },
      output: { manualChunks: { three: ['three', 'three/addons/controls/OrbitControls.js'] } },
    },
  },
});
