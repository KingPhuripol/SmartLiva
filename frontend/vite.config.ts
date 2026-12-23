import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), tailwindcss()],
  // The API serves this folder, so one process is enough to run the whole app.
  build: { outDir: '../public', emptyOutDir: true },
  server: {
    port: 5173,
  },
})
