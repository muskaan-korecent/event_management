import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import frappeui from 'frappe-ui/vite'

export default defineConfig({
  // Keep the Vue app on Vite and proxy Frappe endpoints during development.
  plugins: [
    frappeui({
      frappeProxy: {
        source: '^/(desk|app|login|api|assets|files|private|website_script\\.js)',
      },
      jinjaBootData: false,
      buildConfig: false,
    }),
    vue(),
  ],
  optimizeDeps: {
    exclude: ['frappe-ui/charts'],
  },
})
