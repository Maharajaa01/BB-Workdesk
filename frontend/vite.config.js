import path from 'path'
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import frappeui from 'frappe-ui/vite'

const api = process.env.WORKDESK_API

export default defineConfig({
  plugins: [
    frappeui({
      frappeProxy: !api,
      lucideIcons: true,
      jinjaBootData: true,
      frappeTypes: false,
      buildConfig: {
        outDir: '../bb_workdesk/public/frontend',
        indexHtmlPath: '../bb_workdesk/www/workdesk.html',
        emptyOutDir: true,
        sourcemap: false,
      },
    }),
    vue(),
  ],
  resolve: { alias: { '@': path.resolve(__dirname, 'src') } },
  server: api ? { proxy: { '^/(api|private)': { target: api } } } : {},
  optimizeDeps: { include: ['feather-icons', 'tailwind.config.js'] },
})
