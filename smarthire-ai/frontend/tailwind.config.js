/** @type {import('tailwindcss').Config} */
export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["Inter", "system-ui", "sans-serif"],
        serif: ["'Playfair Display'", "'Instrument Serif'", "Georgia", "serif"],
        display: ["'Playfair Display'", "Inter", "system-ui", "sans-serif"],
      },
      colors: {
        obsidian: {
          950: "#070B14",
          900: "#0C121F",
          850: "#101726",
          800: "#141D2F",
          700: "#1D283E",
        },
        cream: {
          50: "#FBF7F1",
          100: "#F6EFE4",
          200: "#EDE2D1",
        },
        coral: {
          400: "#FB7A68",
          500: "#F46049",
          600: "#DF4B35",
        },
      },
      boxShadow: {
        glow: "0 0 36px -8px rgba(244, 96, 73, 0.45)",
        card: "0 14px 36px -18px rgba(0, 0, 0, 0.65)",
      },
    },
  },
  plugins: [],
};
