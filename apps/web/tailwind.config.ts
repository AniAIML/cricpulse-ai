import type { Config } from "tailwindcss";

const config: Config = {
  darkMode: "class",
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        navy: {
          950: "#050B16",
          900: "#0A1326",
          800: "#101E38",
          700: "#172A4E",
        },
        electric: {
          400: "#38BDF8",
          500: "#0EA5E9",
          600: "#0284C7",
        },
        turf: {
          400: "#34D399",
          500: "#10B981",
          600: "#059669",
        },
      },
    },
  },
  plugins: [],
};

export default config;
