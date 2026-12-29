// The Chapter 3 presentation as one HTML file that opens by double-click, with no internet.
import { resolve } from 'node:path';
import { defineConfig, type Plugin } from 'vite';

/** Puts the built script and styles inside the page. */
const oneFile: Plugin = {
  name: 'one-file',
  enforce: 'post',
  generateBundle(_, bundle) {
    const page = Object.values(bundle).find(f => f.fileName.endsWith('.html'));
    if (page?.type !== 'asset') return;
    let html = String(page.source);
    for (const [name, file] of Object.entries(bundle)) {
      const tag = (kind: 'script' | 'link') => new RegExp(kind === 'script' ? `<script[^>]*src="[^"]*${name}"[^>]*></script>` : `<link[^>]*href="[^"]*${name}"[^>]*>`);
      // A function as the replacement: "$" in the code must stay as it is.
      if (file.type === 'chunk') html = html.replace(tag('script'), '').replace('</body>', () => `<script type="module">${file.code.replaceAll('</script', '<\\/script')}</script></body>`);
      else if (name.endsWith('.css')) html = html.replace(tag('link'), () => `<style>${file.source}</style>`);
      else continue;
      delete bundle[name];
    }
    page.source = html;
  },
};

export default defineConfig({
  root: resolve(import.meta.dirname, 'present'),
  base: './',
  plugins: [oneFile],
  build: {
    outDir: resolve(import.meta.dirname, 'dist-present'), emptyOutDir: true,
    assetsInlineLimit: 1e8, modulePreload: false, chunkSizeWarningLimit: 4000,
  },
});
