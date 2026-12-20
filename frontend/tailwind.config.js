/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: { extend: { colors: { factory: { base: "#090c0b", panel: "#111614", green: "#76f28c" } } } },
  plugins: [],
};
