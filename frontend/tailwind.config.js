/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        skybrand: {
          primary: '#38BDF8',
          secondary: '#60A5FA',
          deep: '#1D4ED8',
          light: '#E0F2FE',
          pale: '#F0F9FF',
          ink: '#172554',
          muted: '#64748B',
          success: '#16A34A',
          warning: '#F59E0B',
          danger: '#DC2626',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'Segoe UI', 'Roboto', 'sans-serif'],
      },
      boxShadow: {
        cloud: '0 10px 30px -10px rgba(29, 78, 216, 0.12)',
        soft: '0 4px 16px -4px rgba(23, 37, 84, 0.08)',
      },
      keyframes: {
        drift: {
          '0%, 100%': { transform: 'translateX(0px) translateY(0px)' },
          '50%': { transform: 'translateX(14px) translateY(-4px)' },
        },
        floatSlow: {
          '0%, 100%': { transform: 'translateY(0px)' },
          '50%': { transform: 'translateY(-6px)' },
        },
      },
      animation: {
        drift: 'drift 10s ease-in-out infinite',
        floatSlow: 'floatSlow 5s ease-in-out infinite',
      },
    },
  },
  plugins: [],
};

