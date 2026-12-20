import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import tailwindcss from '@tailwindcss/vite';

export default defineConfig({
  plugins: [react(), tailwindcss()],
  optimizeDeps: {
    entries: ['index.html'],
  },
  server: {
    host: '0.0.0.0',
    port: 3000,
    allowedHosts: true,
    hmr: false,
    ws: false,
    watch: {
      ignored: [
        '**/node_modules/**',
        '**/.git/**',
        '**/.aistudio/**',
        '**/EVIDENCE/**',
        '**/CALIBRATIONS/**',
        '**/FINDINGS/**',
        '**/CONTROL/**',
        '**/WORKBOOK/**',
        '**/INDEX/**',
        '**/WO90355_scratch/**',
        '**/out/**',
        '**/tools/**',
        '**/lib/**',
        '**/tests/**',
        '**/upload/**',
        '**/*.bin',
        '**/*.zip',
        '**/*.pdf',
        '**/*.xlsx',
        '**/*.tsv',
        '**/*.csv',
      ],
    },
  },
});
