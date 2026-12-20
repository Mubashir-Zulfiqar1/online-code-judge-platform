"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { ArrowRight, CheckCircle2, Flame, Send, Target, Trophy } from "lucide-react";
import { getProblems, getStoredUser, getSubmissions } from "@/lib/api";
import { Problem, Submission, User } from "@/lib/demo";
import Sidebar from "@/components/Sidebar";
import { Card, DemoBanner, DifficultyBadge, Tag, VerdictBadge } from "@/components/ui";

export default function DashboardPage() {
  const [user, setUser] = useState<User | null>(null);
  const [problems, setProblems] = useState<Problem[]>([]);
  const [subs, setSubs] = useState<Submission[]>([]);
  const [demo, setDemo] = useState(false);
  useEffect(() => {
    setUser(getStoredUser());
    Promise.all([getProblems(), getSubmissions()]).then(([p, s]) => {
      setProblems(p.data); setSubs(s.data); setDemo(p.demo || s.demo);
    });
  }, []);
  const accepted = subs.filter((s) => s.verdict === "Accepted").length;
  const stats = [
    { icon: CheckCircle2, label: "Accepted", value: accepted, sub: `of ${subs.length} submissions` },
    { icon: Send, label: "Submissions", value: subs.length, sub: "all languages" },
    { icon: Target, label: "Accuracy", value: subs.length ? `${Math.round((accepted / subs.length) * 100)}%` : "—", sub: "accepted rate" },
    { icon: Flame, label: "Day streak", value: 4, sub: "keep it going" },
  ];
  return (
    <div className="mx-auto flex max-w-7xl gap-6 px-4 py-10 sm:px-6">
      <Sidebar />
      <div className="min-w-0 flex-1">
        <h1 className="text-3xl font-extrabold tracking-tight text-white">
          {user ? `Welcome back, ${user.name.split(" ")[0]}` : "Your dashboard"}
        </h1>
        <p className="mt-1 text-slate-400">Track progress, review verdicts and pick your next problem.</p>
        <div className="mt-6"><DemoBanner show={demo} /></div>
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {stats.map(({ icon: Icon, label, value, sub }) => (
            <Card key={label} className="p-5">
              <span className="grid h-10 w-10 place-items-center rounded-xl bg-gradient-to-br from-brand-600/70 to-cyan-500/50"><Icon className="h-5 w-5 text-white" /></span>
              <p className="mt-3 text-3xl font-extrabold text-white">{value}</p>
              <p className="text-sm font-medium text-slate-300">{label}</p>
              <p className="text-xs text-slate-500">{sub}</p>
            </Card>
          ))}
        </div>

        <div className="mt-8 grid gap-6 xl:grid-cols-5">
          <Card className="p-6 xl:col-span-3">
            <h2 className="flex items-center gap-2 font-bold text-white"><Trophy className="h-4 w-4 text-amber-300" /> Recent submissions</h2>
            <div className="mt-4 divide-y divide-white/5">
              {subs.map((s) => (
                <Link key={s.id} href={`/problems/${s.problemId}`} className="flex flex-wrap items-center gap-3 py-3 transition hover:bg-white/[0.03]">
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-sm font-semibold text-slate-100">{s.problemTitle}</p>
                    <p className="text-xs capitalize text-slate-500">{s.language} · {s.createdAt} · {s.runtimeMs} ms</p>
                  </div>
                  <span className="text-sm font-bold text-slate-200">{s.score}/100</span>
                  <VerdictBadge verdict={s.verdict} />
                </Link>
              ))}
              {subs.length === 0 && <p className="py-6 text-sm text-slate-500">No submissions yet — solve your first problem.</p>}
            </div>
          </Card>
          <Card className="p-6 xl:col-span-2">
            <div className="flex items-center justify-between">
              <h2 className="font-bold text-white">Recommended next</h2>
              <Link href="/problems" className="inline-flex items-center gap-1 text-xs font-semibold text-brand-400">All problems <ArrowRight className="h-3.5 w-3.5" /></Link>
            </div>
            <div className="mt-4 space-y-3">
              {problems.slice(0, 4).map((p) => (
                <Link key={p.id} href={`/problems/${p.id}`} className="block rounded-xl bg-white/[0.04] p-4 ring-1 ring-white/10 transition hover:ring-brand-400/40">
                  <div className="flex items-center justify-between gap-2">
                    <p className="truncate text-sm font-semibold text-white">{p.title}</p>
                    <DifficultyBadge level={p.difficulty} />
                  </div>
                  <div className="mt-2 flex flex-wrap gap-1.5">{p.tags.map((t) => <Tag key={t}>{t}</Tag>)}</div>
                </Link>
              ))}
            </div>
            <div className="mt-5">
              <div className="flex justify-between text-xs text-slate-400"><span>Course progress</span><span>{problems.length ? Math.round((accepted / problems.length) * 100) : 0}%</span></div>
              <div className="mt-2 h-2.5 overflow-hidden rounded-full bg-white/10">
                <div className="h-full rounded-full bg-gradient-to-r from-brand-500 to-cyan-400 transition-all" style={{ width: `${problems.length ? Math.min(100, (accepted / problems.length) * 100) : 0}%` }} />
              </div>
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}
