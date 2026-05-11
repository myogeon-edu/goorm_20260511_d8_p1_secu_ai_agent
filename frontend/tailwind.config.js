/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        sentinel: {
          bg: "#0b1220",
          card: "#111a2e",
          border: "#1e2a45",
          accent: "#3b82f6",
          danger: "#ef4444",
          warn: "#f59e0b",
          ok: "#22c55e",
        },
      },
    },
  },
  plugins: [],
};
