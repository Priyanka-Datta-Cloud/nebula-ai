import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        void: "#0A0B10",
        surface: "#14161D",
        "surface-raised": "#1B1E27",
        border: "#262A35",
        "text-primary": "#F4F5F7",
        "text-secondary": "#9298A6",
        "accent-violet": "#8B6CFF",
        "accent-cyan": "#4DD8E8",
        "accent-magenta": "#FF6CD9",
      },
      fontFamily: {
        display: ["var(--font-display)", "sans-serif"],
        sans: ["var(--font-sans)", "sans-serif"],
        mono: ["var(--font-mono)", "monospace"],
      },
      keyframes: {
        breathe: {
          "0%, 100%": { transform: "scale(1)", opacity: "0.9" },
          "50%": { transform: "scale(1.06)", opacity: "1" },
        },
        pulseCore: {
          "0%, 100%": { opacity: "0.6" },
          "50%": { opacity: "1" },
        },
        fadeUp: {
          "0%": { opacity: "0", transform: "translateY(4px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
      },
      animation: {
        breathe: "breathe 4s ease-in-out infinite",
        "pulse-core": "pulseCore 1.4s ease-in-out infinite",
        "fade-up": "fadeUp 0.15s ease-out",
      },
    },
  },
  plugins: [],
};

export default config;
