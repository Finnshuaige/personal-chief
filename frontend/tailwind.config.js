/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        chef: {
          50: "#fff8f0",
          100: "#ffeed9",
          200: "#ffd9b3",
          300: "#ffbd80",
          400: "#ff9a4d",
          500: "#ff7726",
          600: "#e85d1a",
          700: "#c14817",
          800: "#9a3a18",
          900: "#7c3218",
        },
      },
    },
  },
  plugins: [],
};