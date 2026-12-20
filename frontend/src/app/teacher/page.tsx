"use client";
import { FormEvent, useEffect, useState } from "react";
import { CheckCircle2, Loader2, PlusCircle } from "lucide-react";
import { createProblem, getAllSubmissions } from "@/lib/api";
import { Submission } from "@/lib/demo";
import Sidebar from "@/components/Sidebar";
import { Card, DemoBanner, VerdictBadge, inputCls, labelCls, primaryBtn } from "@/components/ui";

export default function TeacherPage() {
  const [subs, setSubs] = useState<Submission[]>([]);
  const [demo, setDemo] = useState(false);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");
  const [form, setForm] = useState({
    title: "", difficulty: "Easy", tags: "", description: "",
    inputFormat: "", outputFormat: "", constraints: "",
    publicInput: "", publicOutput: "", hiddenTests: "",
    timeLimitMs: 2000, memoryLimitMb: 256,
  });
  useEffect(() => { getAllSubmissions().then((r) => { setSubs(r.data); setDemo(r.demo); }); }, []);
  const set = (k: keyof typeof form) => (e: { target: { value: string } }) =>
    setForm({ ...form, [k]: k === "timeLimitMs" || k === "memoryLimitMb" ? Number(e.target.value) : e.target.value });

  async function submit(e: FormEvent) {
    e.preventDefault(); setBusy(true); setNotice("");
    const r = await createProblem({
      ...form,
      tags: form.tags.split(",").map((t) => t.trim()).filter(Boolean),
      constraints: form.constraints.split("\n").filter(Boolean),
      examples: [{ input: form.publicInput, output: form.publicOutput }],
    });
    setBusy(false); setDemo(r.demo);
    setNotice(r.demo
      ? "Demo mode: problem validated locally but not saved — start the backend to publish it."
      : `Problem published with id ${r.data.id}.`);
  }
  return (
    <div className="mx-auto flex max-w-7xl gap-6 px-4 py-10 sm:px-6">
      <Sidebar />
      <div className="min-w-0 flex-1">
        <h1 className="text-3xl font-extrabold tracking-tight text-white">Teacher studio</h1>
        <p className="mt-1 text-slate-400">Create problems with public and hidden tests, and review student submissions.</p>
        <div className="mt-6"><DemoBanner show={demo} /></div>
        {notice && (
          <p className="mb-5 flex items-start gap-2 rounded-xl border border-emerald-400/30 bg-emerald-400/10 px-4 py-3 text-sm text-emerald-200">
            <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" /> {notice}
          </p>
        )}
        <div className="grid gap-6 xl:grid-cols-2">
          <Card className="p-7">
            <h2 className="flex items-center gap-2 font-bold text-white"><PlusCircle className="h-5 w-5 text-brand-400" /> Create problem</h2>
            <form onSubmit={submit} className="mt-5 space-y-4">
              <div className="grid gap-4 sm:grid-cols-3">
                <div className="sm:col-span-2"><label className={labelCls}>Title</label>
                  <input required value={form.title} onChange={set("title")} placeholder="e.g. Two Sum" className={inputCls} /></div>
                <div><label className={labelCls}>Difficulty</label>
                  <select value={form.difficulty} onChange={set("difficulty")} className={`${inputCls} bg-panel`}>
                    <option>Easy</option><option>Medium</option><option>Hard</option>
                  </select></div>
              </div>
              <div><label className={labelCls}>Tags (comma separated)</label>
                <input value={form.tags} onChange={set("tags")} placeholder="Arrays, Hash Map" className={inputCls} /></div>
              <div><label className={labelCls}>Description</label>
                <textarea required rows={4} value={form.description} onChange={set("description")} placeholder="Problem statement…" className={inputCls} /></div>
              <div className="grid gap-4 sm:grid-cols-2">
                <div><label className={labelCls}>Input format</label>
                  <textarea rows={2} value={form.inputFormat} onChange={set("inputFormat")} className={inputCls} /></div>
                <div><label className={labelCls}>Output format</label>
                  <textarea rows={2} value={form.outputFormat} onChange={set("outputFormat")} className={inputCls} /></div>
              </div>
              <div><label className={labelCls}>Constraints (one per line)</label>
                <textarea rows={2} value={form.constraints} onChange={set("constraints")} placeholder={"1 <= n <= 10^5"} className={`${inputCls} font-mono`} /></div>
              <div className="grid gap-4 sm:grid-cols-2">
                <div><label className={labelCls}>Public test input</label>
                  <textarea required rows={3} value={form.publicInput} onChange={set("publicInput")} className={`${inputCls} font-mono`} /></div>
                <div><label className={labelCls}>Public test output</label>
                  <textarea required rows={3} value={form.publicOutput} onChange={set("publicOutput")} className={`${inputCls} font-mono`} /></div>
              </div>
              <div><label className={labelCls}>Hidden tests (JSON or notes for backend)</label>
                <textarea rows={3} value={form.hiddenTests} onChange={set("hiddenTests")} placeholder='[{"input":"…","output":"…"}]' className={`${inputCls} font-mono`} /></div>
              <div className="grid gap-4 sm:grid-cols-2">
                <div><label className={labelCls}>Time limit (ms)</label>
                  <input type="number" min={100} value={form.timeLimitMs} onChange={set("timeLimitMs")} className={inputCls} /></div>
                <div><label className={labelCls}>Memory limit (MB)</label>
                  <input type="number" min={16} value={form.memoryLimitMb} onChange={set("memoryLimitMb")} className={inputCls} /></div>
              </div>
              <button type="submit" disabled={busy} className={`${primaryBtn} w-full`}>
                {busy && <Loader2 className="h-4 w-4 animate-spin" />} Publish problem
              </button>
            </form>
          </Card>

          <Card className="h-fit overflow-hidden">
            <h2 className="border-b border-white/10 px-6 py-4 font-bold text-white">Student submissions</h2>
            <div className="divide-y divide-white/5">
              {subs.map((s) => (
                <div key={s.id} className="px-6 py-4">
                  <div className="flex flex-wrap items-center gap-2">
                    <p className="min-w-0 flex-1 truncate text-sm font-semibold text-white">{s.problemTitle}</p>
                    <VerdictBadge verdict={s.verdict} />
                  </div>
                  <p className="mt-1 text-xs capitalize text-slate-500">
                    {s.userName} · {s.language} · score {s.score}/100 · {s.runtimeMs} ms · {s.createdAt}
                  </p>
                </div>
              ))}
              {subs.length === 0 && <p className="px-6 py-8 text-sm text-slate-500">No submissions yet.</p>}
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}
