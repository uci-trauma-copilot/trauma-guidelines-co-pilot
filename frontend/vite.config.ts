import { defineConfig } from 'vitest/config'
import { loadEnv } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig(({ mode }) => ({
  plugins: [react()],
  server: {
    proxy: {
      // Set API_PROXY_TARGET to point at a second backend on another port, for example from a worktree.
      '/api': loadEnv(mode, '.', 'API_PROXY_TARGET').API_PROXY_TARGET ?? 'http://localhost:8000',
    },
  },
  build: {
    outDir: 'dist',
  },
  test: {
    environment: 'jsdom',
  },
}))
