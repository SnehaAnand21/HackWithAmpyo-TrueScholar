/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        scholar: {
          950: "#041e1d",
          900: "#062c2b",
          800: "#0b3d3b",
          700: "#0f524f",
          600: "#0f766e",
          500: "#00b894",
          100: "#e6f7f3",
          50: "#f4f8f7",
        },
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "-apple-system", "sans-serif"],
        serif: ["Georgia", "Cambria", "serif"],
      },
    },
  },
  plugins: [],
};
