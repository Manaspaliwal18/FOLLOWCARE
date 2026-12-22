/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        brand: {
          50: '#eef6f3',
          100: '#dcebe5',
          200: '#bad7cb',
          300: '#8db9a8',
          400: '#5b9784',
          500: '#347c6e',
          600: '#22675e',
          700: '#18544e',
          800: '#12433f',
          900: '#0d3432',
          950: '#082523',
        },
        clinical: {
          emerald: '#347c6e',
          teal: '#22675e',
          slate: '#183b39',
          card: '#ffffff',
          subtle: '#f8fafc',
          border: '#e2e8f0'
        }
      }
    },
  },
  plugins: [],
}
