import react from '@vitejs/plugin-react';
import { defineConfig } from 'vitest/config';

export default defineConfig(({ mode }) => {
  // For the internet: without the logger, which needs the laptop, and without the style sheet.
  // It has its own folder, so that it never replaces the pages that logger_server.py serves from dist/.
  const online = mode === 'online';
  return {
    plugins: [react()],
    build: {
      outDir: online ? 'dist-online' : 'dist',
      chunkSizeWarningLimit: 700, // three.js, loaded after the page is on screen
      rollupOptions: { input: ['index.html', 'dashboard/index.html', ...(online ? [] : ['logger/index.html', 'style/index.html'])] },
    },
    server: {
      host: '127.0.0.1', port: 5173, strictPort: true,
      proxy: { '/api': 'http://127.0.0.1:8765' }, // logger_server.py --dev
    },
    test: { environment: 'jsdom', setupFiles: 'tests/setup.ts', css: { modules: { classNameStrategy: 'non-scoped' } } },
  };
});
