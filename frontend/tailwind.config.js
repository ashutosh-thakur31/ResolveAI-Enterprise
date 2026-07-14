/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        void: "#0B1120",
        panel: "#141B2D",
        panel2: "#1A2338",
        steel: "#2A3550",
        steelLight: "#3A4666",
        signal: {
          DEFAULT: "#22D3C7",
          dim: "#0F6E68",
        },
        amber: {
          DEFAULT: "#F5A524",
        },
        ember: {
          DEFAULT: "#F0483E",
        },
        mint: {
          DEFAULT: "#34D399",
        },
        ink: "#E7ECF5",
        muted: "#8B96AD",
        // Light mode surface tokens
        paper: "#F6F7FB",
        paperPanel: "#FFFFFF",
        paperLine: "#E3E7F0",
      },
      fontFamily: {
        display: ["'IBM Plex Sans'", "system-ui", "sans-serif"],
        body: ["'IBM Plex Sans'", "system-ui", "sans-serif"],
        mono: ["'IBM Plex Mono'", "ui-monospace", "monospace"],
      },
      boxShadow: {
        glow: "0 0 0 1px rgba(34,211,199,0.15), 0 0 24px rgba(34,211,199,0.12)",
      },
      keyframes: {
        pulseRing: {
          "0%, 100%": { opacity: "1" },
          "50%": { opacity: "0.55" },
        },
      },
      animation: {
        pulseRing: "pulseRing 2s ease-in-out infinite",
      },
    },
  },
  plugins: [],
};
