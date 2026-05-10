/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx,ts,tsx}"],
  theme: {
    extend: {
      colors: {
        surface: {
          DEFAULT: "#111827",  // gray-900
          card:    "#1f2937",  // gray-800
          hover:   "#374151",  // gray-700
        },
      },
    },
  },
  plugins: [],
};
