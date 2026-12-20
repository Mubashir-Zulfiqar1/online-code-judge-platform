import Link from "next/link";
import { ArrowRight, CheckCircle2, Code2, Cpu, Gauge, GraduationCap, Play, ShieldCheck, Trophy, Users } from "lucide-react";
import { DEMO_PROBLEMS } from "@/lib/demo";
import { Card, DifficultyBadge, Tag } from "@/components/ui";

const FEATURES = [
  { icon: Code2, title: "Monaco editor", text: "The same editor engine as VS Code, with syntax highlighting, starter code and autosave for Python, C++ and Java." },
  { icon: Gauge, title: "Instant verdicts", text: "Run public tests while you work, then submit against hidden tests for Accepted, Wrong Answer, TLE and more." },
  { icon: ShieldCheck, title: "Isolated judging", text: "Every submission runs in a sandboxed worker with strict time and memory limits — never on the web server." },
  { icon: GraduationCap, title: "Teacher studio", text: "Teachers create problems, attach public and hidden test cases, and review every student submission." },
  { icon: Users, title: "Role-based access", text: "Separate student, teacher and admin accounts with JWT authentication and a dedicated admin console." },
  { icon: Cpu, title: "Modern stack", text: "Next.js frontend, FastAPI backend, PostgreSQL storage and a Redis-backed judge queue." },
];
const STATS = [
  { value: "3", label: "Languages" }, { value: "6+", label: "Starter problems" },
  { value: "<2s", label: "Typical verdict" }, { value: "100%", label: "Hidden-test coverage" },
];
export default function LandingPage() {
  return (
    <div className="mx-auto max-w-7xl px-4 sm:px-6">
      <section className="grid items-center gap-12 py-16 lg:grid-cols-2 lg:py-24">
        <div>
          <span className="inline-flex items-center gap-2 rounded-full bg-brand-500/15 px-3 py-1 text-xs font-semibold text-brand-100 ring-1 ring-brand-400/30">
            <Trophy className="h-3.5 w-3.5" /> Online Code Judge · Version 2
          </span>
          <h1 className="mt-6 text-4xl font-extrabold leading-tight tracking-tight text-white sm:text-6xl">
            Write code. Run tests. <span className="bg-gradient-to-r from-brand-400 to-cyan-300 bg-clip-text text-transparent">Get judged instantly.</span>
          </h1>
          <p className="mt-5 max-w-xl text-lg leading-relaxed text-slate-400">
            A professional programming-practice platform for students and teachers — split-screen problem solving,
            public and hidden test cases, and clear verdicts with runtime and memory usage.
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <Link href="/problems" className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-brand-600 to-cyan-500 px-6 py-3 text-sm font-semibold text-white shadow-glow transition hover:brightness-110">
              Start solving <ArrowRight className="h-4 w-4" />
            </Link>
            <Link href="/register" className="inline-flex items-center gap-2 rounded-xl border border-white/15 bg-white/5 px-6 py-3 text-sm font-semibold text-white transition hover:bg-white/10">
              Create free account
            </Link>
          </div>
          <div className="mt-10 grid grid-cols-2 gap-4 sm:grid-cols-4">
            {STATS.map((s) => (
              <div key={s.label}><p className="text-2xl font-extrabold text-white">{s.value}</p><p className="text-xs uppercase tracking-wide text-slate-500">{s.label}</p></div>
            ))}
          </div>
        </div>
        <Card className="overflow-hidden shadow-glow">
          <div className="flex items-center justify-between border-b border-white/10 bg-white/5 px-4 py-3">
            <div className="flex gap-1.5"><span className="h-3 w-3 rounded-full bg-rose-500" /><span className="h-3 w-3 rounded-full bg-amber-400" /><span className="h-3 w-3 rounded-full bg-emerald-500" /></div>
            <span className="text-xs font-medium text-slate-400">two_sum.py · Python 3</span>
            <span className="inline-flex items-center gap-1 rounded-md bg-emerald-500/15 px-2 py-0.5 text-xs font-semibold text-emerald-300"><CheckCircle2 className="h-3.5 w-3.5" /> Accepted</span>
          </div>
          <pre className="overflow-x-auto p-5 font-mono text-[13px] leading-relaxed text-slate-300">{`def two_sum(nums, target):
    seen = {}
    for i, x in enumerate(nums):
        if target - x in seen:
            return seen[target - x], i
        seen[x] = i

# Public tests: 3/3 passed
# Hidden tests: 12/12 passed
# Runtime 42 ms · Memory 14.2 MB`}</pre>
          <div className="flex items-center gap-3 border-t border-white/10 px-4 py-3">
            <span className="inline-flex items-center gap-1.5 rounded-lg bg-white/5 px-3 py-1.5 text-xs font-semibold text-slate-200 ring-1 ring-white/10"><Play className="h-3.5 w-3.5" /> Run</span>
            <span className="rounded-lg bg-gradient-to-r from-brand-600 to-cyan-500 px-3 py-1.5 text-xs font-semibold text-white">Submit</span>
            <span className="ml-auto text-xs text-slate-500">Score 100 / 100</span>
          </div>
        </Card>
      </section>

      <section className="py-10">
        <h2 className="text-3xl font-extrabold tracking-tight text-white">Everything a coding class needs</h2>
        <p className="mt-2 max-w-2xl text-slate-400">Built for coursework and contests alike — no setup for students, full control for teachers.</p>
        <div className="mt-8 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map(({ icon: Icon, title, text }) => (
            <Card key={title} className="p-6 transition hover:border-brand-400/40">
              <span className="grid h-11 w-11 place-items-center rounded-xl bg-gradient-to-br from-brand-600/70 to-cyan-500/50"><Icon className="h-5 w-5 text-white" /></span>
              <h3 className="mt-4 font-bold text-white">{title}</h3>
              <p className="mt-1.5 text-sm leading-relaxed text-slate-400">{text}</p>
            </Card>
          ))}
        </div>
      </section>

      <section className="py-14">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div><h2 className="text-3xl font-extrabold tracking-tight text-white">Featured problems</h2>
          <p className="mt-2 text-slate-400">Pick one and open the split-screen solver.</p></div>
          <Link href="/problems" className="inline-flex items-center gap-1.5 text-sm font-semibold text-brand-400 hover:text-brand-100">View all problems <ArrowRight className="h-4 w-4" /></Link>
        </div>
        <div className="mt-8 grid gap-5 md:grid-cols-3">
          {DEMO_PROBLEMS.slice(0, 3).map((p) => (
            <Link key={p.id} href={`/problems/${p.id}`}>
              <Card className="h-full p-6 transition hover:-translate-y-0.5 hover:border-brand-400/40">
                <div className="flex items-center justify-between"><DifficultyBadge level={p.difficulty} /><span className="text-xs text-slate-500">{p.acceptance}% acceptance</span></div>
                <h3 className="mt-3 font-bold text-white">{p.title}</h3>
                <p className="mt-1.5 line-clamp-2 text-sm text-slate-400">{p.description}</p>
                <div className="mt-4 flex flex-wrap gap-1.5">{p.tags.map((t) => <Tag key={t}>{t}</Tag>)}</div>
              </Card>
            </Link>
          ))}
        </div>
      </section>
    </div>
  );
}
