/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        // Paleta CLEBC extraída de logo.png
        clebc: {
          primary: '#FC8C12',      // Naranja principal
          'primary-hover': '#F98F1D',
          'primary-light': '#FC9F3B',
          'primary-lighter': '#FDAF5B',
          secondary: '#EFDCC3',    // Beige cálido
          'secondary-light': '#DED0C0', // Crema suave
          background: '#E6E0DB',   // Fondo página
          card: '#FFFFFF',         // Blanco tarjetas
          text: '#333333',         // Texto principal
          'text-secondary': '#666666',
          success: '#27AE60',
          warning: '#F39C12',
          error: '#E74C3C',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
      },
      boxShadow: {
        'card': '0 2px 8px rgba(0, 0, 0, 0.08)',
        'card-hover': '0 4px 16px rgba(0, 0, 0, 0.12)',
      },
      borderRadius: {
        'card': '12px',
      },
    },
  },
  plugins: [],
}