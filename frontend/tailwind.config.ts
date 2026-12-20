import type { Config } from "tailwindcss";
const config: Config = {
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        ink: "#070b14",
        panel: "#0d1424",
        brand: { 50:"#eef2ff",100:"#e0e7ff",400:"#818cf8",500:"#6366f1",600:"#4f46e5",700:"#4338ca" },
        accent: "#22d3ee",
      },
      boxShadow: {
        glow: "0 0 0 1px rgba(129,140,248,.25), 0 20px 60px -20px rgba(79,70,229,.55)",
        card: "0 10px 40px -12px rgba(0,0,0,.55)",
      },
      backgroundImage: {
        "hero-glow": "radial-gradient(60rem 30rem at 20% -10%, rgba(99,102,241,.35), transparent 60%), radial-gradient(50rem 26rem at 90% 0%, rgba(34,211,238,.22), transparent 55%)",
      },
    },
  },
  plugins: [],
};
export default config;
