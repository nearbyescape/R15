import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: { sans: ["'Manrope Variable'", "Manrope", "system-ui", "sans-serif"] },
      colors: {
        ink: "rgb(var(--ink) / <alpha-value>)", body: "rgb(var(--body) / <alpha-value>)", muted: "rgb(var(--muted) / <alpha-value>)", line: "rgb(var(--line) / <alpha-value>)",
        canvas: "rgb(var(--canvas) / <alpha-value>)", card: "rgb(var(--card) / <alpha-value>)", soft: "rgb(var(--soft) / <alpha-value>)",
        lime: { DEFAULT: "rgb(var(--lime) / <alpha-value>)", deep: "rgb(var(--lime-deep) / <alpha-value>)" },
        gain: "rgb(var(--gain) / <alpha-value>)", "gain-soft": "rgb(var(--gain-soft) / <alpha-value>)", loss: "rgb(var(--loss) / <alpha-value>)", "loss-soft": "rgb(var(--loss-soft) / <alpha-value>)",
        info: "rgb(var(--info) / <alpha-value>)",
      },
      boxShadow: { card: "0 1px 2px rgba(18,19,25,.04), 0 8px 24px -12px rgba(18,19,25,.12)" },
      keyframes: {
        marquee: { from: { transform: "translateX(0)" }, to: { transform: "translateX(-50%)" } },
        ping2: { "0%": { transform: "scale(1)", opacity: ".7" }, "100%": { transform: "scale(2.4)", opacity: "0" } },
        shimmer: { "0%": { backgroundPosition: "-400px 0" }, "100%": { backgroundPosition: "400px 0" } },
      },
      animation: {
        marquee: "marquee 40s linear infinite", ping2: "ping2 1.6s cubic-bezier(0,0,.2,1) infinite",
        shimmer: "shimmer 1.4s linear infinite",
      },
    },
  },
  plugins: [],
};
export default config;
