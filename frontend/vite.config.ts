import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import frappeui from 'frappe-ui/vite'

export default defineConfig({

  plugins: [
    frappeui({
      frappeProxy: {
        source: '^/(desk|app|login|api|assets|files|private|website_script\\.js|event_management/event/)',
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
