import react from '@vitejs/plugin-react';
import { defineConfig } from 'vitest/config';

export default defineConfig(({ mode }) => {
  // For the internet: without the logger and the demo's controls, which need the laptop, and without the style sheet.
  // It has its own folder, so that it never replaces the pages that logger_server.py serves from dist/.
  const online = mode === 'online';
  return {
    plugins: [react()],
    build: {
      outDir: online ? 'dist-online' : 'dist',
      chunkSizeWarningLimit: 700, // three.js, loaded after the page is on screen
      rollupOptions: { input: ['index.html', 'dashboard/index.html', ...(online ? [] : ['demo/index.html', 'logger/index.html', 'style/index.html'])] },
    },
    server: {
      host: '127.0.0.1', port: 5173, strictPort: true,
      // demo_server.py --dev and logger_server.py --dev
      proxy: { '/api/demo': 'http://127.0.0.1:8766', '/api': 'http://127.0.0.1:8765' },
    },
    test: { environment: 'jsdom', setupFiles: 'tests/setup.ts', css: { modules: { classNameStrategy: 'non-scoped' } } },
  };
});
