import frappeUIPreset from 'frappe-ui/tailwind'

// The same blue and slate greys as BB Help Desk, so staff feel at home.
export default {
  presets: [frappeUIPreset],
  content: ['./index.html', './src/**/*.{vue,js}', './node_modules/frappe-ui/src/**/*.{vue,js,ts}'],
  theme: {
    extend: {
      colors: {
        brand: {
          50: '#eff5ff', 100: '#dbe8fe', 200: '#bfd6fe', 300: '#93bbfd', 400: '#609afa',
          500: '#3b7bf6', 600: '#2563eb', 700: '#1d4fd8', 800: '#1e41af', 900: '#1e3a8a',
        },
        slate: {
          50: '#f8fafc', 100: '#f1f5f9', 200: '#e2e8f0', 300: '#cbd5e1', 400: '#94a3b8',
          500: '#64748b', 600: '#475569', 700: '#334155', 800: '#1e293b', 900: '#0f172a',
        },
        emerald: { 50: '#ecfdf5', 100: '#d1fae5', 200: '#a7f3d0', 600: '#059669', 700: '#047857', 800: '#065f46' },
        amber: { 50: '#fffbeb', 100: '#fef3c7', 200: '#fde68a', 700: '#b45309', 800: '#92400e' },
        red: { 50: '#fef2f2', 100: '#fee2e2', 200: '#fecaca', 500: '#ef4444', 600: '#dc2626', 700: '#b91c1c' },
      },
      borderRadius: { '3xl': '1.5rem' },
      fontFamily: { sans: ['InterVar', 'Inter', 'system-ui', 'sans-serif'] },
      boxShadow: {
        card: '0 1px 2px rgba(15,23,42,.04), 0 1px 3px rgba(15,23,42,.04)',
        pop: '0 12px 32px -8px rgba(15,23,42,.28)',
      },
    },
  },
}
