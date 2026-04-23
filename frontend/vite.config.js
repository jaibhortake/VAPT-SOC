// vite.config.js
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// Optional: remove console.logs in production
const isProduction = process.env.NODE_ENV === 'production'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 3000,
    open: true, // auto-opens browser on dev start
  },
  build: {
    sourcemap: !isProduction, // helpful for debugging
  }
})
