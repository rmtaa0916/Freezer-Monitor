import { defineConfig } from 'vite';

export default defineConfig({
  build: {
    lib: {
      entry: 'src/app.js',
      name: 'ColdwatchSpatial',
      formats: ['iife'],
      fileName: () => 'coldwatch-spatial.js',
    },
    outDir: 'dist/bundle',
    emptyOutDir: true,
    minify: 'oxc',
    sourcemap: false,
    target: 'es2020',
    cssCodeSplit: false,
  },
});
