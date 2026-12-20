import { ReactNode } from "react";
import { FlaskConical } from "lucide-react";

export function Card({ children, className = "" }: { children: ReactNode; className?: string }) {
  return <div className={`rounded-2xl border border-white/10 bg-panel/80 shadow-card backdrop-blur ${className}`}>{children}</div>;
}
export function DifficultyBadge({ level }: { level: string }) {
  const styles: Record<string, string> = {
    Easy: "bg-emerald-500/15 text-emerald-300 ring-emerald-400/30",
    Medium: "bg-amber-500/15 text-amber-300 ring-amber-400/30",
    Hard: "bg-rose-500/15 text-rose-300 ring-rose-400/30",
  };
  return <span className={`inline-flex rounded-full px-2.5 py-0.5 text-xs font-semibold ring-1 ${styles[level] || styles.Medium}`}>{level}</span>;
}
export function VerdictBadge({ verdict }: { verdict: string }) {
  const ok = verdict === "Accepted";
  const warn = verdict.includes("Time") || verdict.includes("Memory");
  const cls = ok ? "bg-emerald-500/15 text-emerald-300 ring-emerald-400/30"
    : warn ? "bg-amber-500/15 text-amber-300 ring-amber-400/30"
    : "bg-rose-500/15 text-rose-300 ring-rose-400/30";
  return <span className={`inline-flex rounded-full px-2.5 py-0.5 text-xs font-semibold ring-1 ${cls}`}>{verdict}</span>;
}
export function Tag({ children }: { children: ReactNode }) {
  return <span className="rounded-md bg-white/5 px-2 py-0.5 text-xs text-slate-300 ring-1 ring-white/10">{children}</span>;
}
export function DemoBanner({ show }: { show: boolean }) {
  if (!show) return null;
  return (
    <div className="mb-5 flex items-start gap-3 rounded-xl border border-amber-400/30 bg-amber-400/10 px-4 py-3 text-sm text-amber-200">
      <FlaskConical className="mt-0.5 h-4 w-4 shrink-0" />
      <p><strong>Demo mode:</strong> the backend API could not be reached, so sample data is shown and judging is simulated locally. Start the FastAPI backend (or set <code className="rounded bg-black/30 px-1">NEXT_PUBLIC_API_URL</code>) for live data.</p>
    </div>
  );
}
export const inputCls = "w-full rounded-xl border border-white/10 bg-white/5 px-3.5 py-2.5 text-sm text-slate-100 placeholder:text-slate-500 outline-none transition focus:border-brand-400 focus:ring-2 focus:ring-brand-500/40";
export const labelCls = "mb-1.5 block text-xs font-semibold uppercase tracking-wide text-slate-400";
export const primaryBtn = "inline-flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-brand-600 to-cyan-500 px-5 py-2.5 text-sm font-semibold text-white shadow-glow transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-50";
export const ghostBtn = "inline-flex items-center justify-center gap-2 rounded-xl border border-white/15 bg-white/5 px-5 py-2.5 text-sm font-semibold text-slate-100 transition hover:bg-white/10 disabled:cursor-not-allowed disabled:opacity-50";
