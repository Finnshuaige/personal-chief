/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        chef: {
          50: "#fef7ee",
          100: "#fdedd3",
          200: "#fad7a5",
          300: "#f5ba6c",
          400: "#ef9632",
          500: "#e67e22",
          600: "#c7651a",
          700: "#a44d18",
          800: "#843e1a",
          900: "#6c3418",
        },
      },
    },
  },
  plugins: [],
};