import { fileURLToPath, URL } from 'node:url'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// Kept as plain .mjs (no TS) so Vite loads it natively without writing its
// config-bundle temp dir into node_modules (blocked in sandboxed shells).
export default defineConfig({
  plugins: [react()],
  // Output and caches live at the repo root so sandboxed dev environments
  // (which cannot write into node_modules or pre-existing subfolders) can
  // still build. `.gitignore` covers ../dist and .vite-cache.
  cacheDir: '../.vite-cache',
  build: {
    outDir: '../dist',
    emptyOutDir: true,
  },
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url)),
    },
  },
})
