"use client";
import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { ArrowRight, Search } from "lucide-react";
import { getProblems } from "@/lib/api";
import { Problem } from "@/lib/demo";
import Sidebar from "@/components/Sidebar";
import { Card, DemoBanner, DifficultyBadge, Tag, inputCls } from "@/components/ui";

const FILTERS = ["All", "Easy", "Medium", "Hard"] as const;
export default function ProblemsPage() {
  const [problems, setProblems] = useState<Problem[]>([]);
  const [demo, setDemo] = useState(false);
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState<(typeof FILTERS)[number]>("All");
  useEffect(() => { getProblems().then((r) => { setProblems(r.data); setDemo(r.demo); }); }, []);
  const visible = useMemo(() => problems.filter((p) =>
    (filter === "All" || p.difficulty === filter) &&
    (p.title.toLowerCase().includes(query.toLowerCase()) || p.tags.join(" ").toLowerCase().includes(query.toLowerCase())),
  ), [problems, query, filter]);
  return (
    <div className="mx-auto flex max-w-7xl gap-6 px-4 py-10 sm:px-6">
      <Sidebar />
      <div className="min-w-0 flex-1">
        <h1 className="text-3xl font-extrabold tracking-tight text-white">Problems</h1>
        <p className="mt-1 text-slate-400">Solve in Python, C++ or Java. Run public tests, then submit against hidden tests.</p>
        <div className="mt-6"><DemoBanner show={demo} /></div>
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500" />
            <input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Search by title or tag…" className={`${inputCls} pl-10`} />
          </div>
          <div className="flex gap-1.5">
            {FILTERS.map((f) => (
              <button key={f} onClick={() => setFilter(f)}
                className={`rounded-xl px-4 py-2.5 text-sm font-semibold transition ${filter === f ? "bg-gradient-to-r from-brand-600 to-cyan-500 text-white shadow-glow" : "border border-white/15 bg-white/5 text-slate-300 hover:bg-white/10"}`}>
                {f}
              </button>
            ))}
          </div>
        </div>
        <Card className="mt-6 overflow-hidden">
          <div className="hidden grid-cols-12 gap-4 border-b border-white/10 bg-white/[0.04] px-6 py-3 text-xs font-bold uppercase tracking-wide text-slate-500 md:grid">
            <span className="col-span-5">Problem</span><span className="col-span-2">Difficulty</span>
            <span className="col-span-2">Acceptance</span><span className="col-span-2">Solved</span><span className="col-span-1 text-right">Open</span>
          </div>
          <div className="divide-y divide-white/5">
            {visible.map((p, i) => (
              <Link key={p.id} href={`/problems/${p.id}`} className="grid grid-cols-1 items-center gap-3 px-6 py-4 transition hover:bg-white/[0.03] md:grid-cols-12 md:gap-4">
                <div className="md:col-span-5">
                  <p className="font-semibold text-white"><span className="mr-2 text-slate-500">{i + 1}.</span>{p.title}</p>
                  <div className="mt-1.5 flex flex-wrap gap-1.5">{p.tags.map((t) => <Tag key={t}>{t}</Tag>)}</div>
                </div>
                <div className="md:col-span-2"><DifficultyBadge level={p.difficulty} /></div>
                <p className="text-sm text-slate-300 md:col-span-2">{p.acceptance}%</p>
                <p className="text-sm text-slate-300 md:col-span-2">{p.solved.toLocaleString()}</p>
                <span className="inline-flex items-center gap-1 text-sm font-semibold text-brand-400 md:col-span-1 md:justify-end">Solve <ArrowRight className="h-4 w-4" /></span>
              </Link>
            ))}
            {visible.length === 0 && <p className="px-6 py-10 text-center text-sm text-slate-500">No problems match your search.</p>}
          </div>
        </Card>
      </div>
    </div>
  );
}
