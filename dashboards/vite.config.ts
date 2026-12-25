import react from '@vitejs/plugin-react';
import { defineConfig } from 'vite';

export default defineConfig({
  plugins: [react()],
  build: {
    chunkSizeWarningLimit: 700, // three.js, loaded after the page is on screen
    rollupOptions: { input: ['index.html', 'dashboard/index.html', 'logger/index.html'] },
  },
  server: {
    host: '127.0.0.1', port: 5173, strictPort: true,
    proxy: { '/api': 'http://127.0.0.1:8765' }, // logger_server.py --dev
  },
});
