"use client";
import dynamic from "next/dynamic";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { ArrowLeft, CheckCircle2, Clock, Cpu, Loader2, Play, RotateCcw, Save, Send, XCircle } from "lucide-react";
import { JudgeResult, getProblem, runCode, submitCode } from "@/lib/api";
import { Language, Problem, STARTER } from "@/lib/demo";
import { Card, DemoBanner, DifficultyBadge, Tag, VerdictBadge, ghostBtn, primaryBtn } from "@/components/ui";

const Editor = dynamic(() => import("@monaco-editor/react"), {
  ssr: false,
  loading: () => <div className="grid h-full place-items-center text-sm text-slate-400"><span className="inline-flex items-center gap-2"><Loader2 className="h-4 w-4 animate-spin" /> Loading editor…</span></div>,
});
const LANGS: { value: Language; label: string; monaco: string }[] = [
  { value: "python", label: "Python 3", monaco: "python" },
  { value: "cpp", label: "C++ 17", monaco: "cpp" },
  { value: "java", label: "Java 17", monaco: "java" },
];

export default function SolvePage({ params }: { params: { id: string } }) {
  const id = Number(params.id) || 1;
  const [problem, setProblem] = useState<Problem | null>(null);
  const [demo, setDemo] = useState(false);
  const [language, setLanguage] = useState<Language>("python");
  const [code, setCode] = useState(STARTER.python);
  const [savedAt, setSavedAt] = useState<string>("");
  const [busy, setBusy] = useState<"run" | "submit" | null>(null);
  const [result, setResult] = useState<JudgeResult | null>(null);
  const [resultKind, setResultKind] = useState<"run" | "submit">("run");
  const firstLoad = useRef(true);

  useEffect(() => {
    getProblem(id).then((r) => { setProblem(r.data); setDemo(r.demo); });
  }, [id]);

  // Restore autosaved code per problem + language
  useEffect(() => {
    const saved = window.localStorage.getItem(`ocj_code_${id}_${language}`);
    setCode(saved ?? STARTER[language]);
    firstLoad.current = true;
  }, [id, language]);

  // Autosave (debounced) to localStorage
  useEffect(() => {
    if (firstLoad.current) { firstLoad.current = false; return; }
    const t = setTimeout(() => {
      window.localStorage.setItem(`ocj_code_${id}_${language}`, code);
      setSavedAt(new Date().toLocaleTimeString());
    }, 600);
    return () => clearTimeout(t);
  }, [code, id, language]);

  async function judge(kind: "run" | "submit") {
    if (!problem) return;
    setBusy(kind); setResultKind(kind);
    const r = kind === "run" ? await runCode(problem, language, code) : await submitCode(problem, language, code);
    setResult(r.data); setDemo(r.demo); setBusy(null);
  }
  function reset() {
    setCode(STARTER[language]);
    window.localStorage.removeItem(`ocj_code_${id}_${language}`);
    setResult(null);
  }

  if (!problem) {
    return <div className="mx-auto max-w-7xl px-6 py-20 text-center text-slate-400"><Loader2 className="mx-auto h-6 w-6 animate-spin" /><p className="mt-3">Loading problem…</p></div>;
  }
  return (
    <div className="mx-auto max-w-[1600px] px-4 py-6 sm:px-6">
      <Link href="/problems" className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-400 hover:text-white">
        <ArrowLeft className="h-4 w-4" /> All problems
      </Link>
      <DemoBanner show={demo} />
      <div className="grid gap-5 xl:grid-cols-2">
        {/* Left: statement */}
        <Card className="max-h-[calc(100vh-11rem)] overflow-y-auto p-7">
          <div className="flex flex-wrap items-center gap-3">
            <h1 className="text-2xl font-extrabold tracking-tight text-white">{problem.title}</h1>
            <DifficultyBadge level={problem.difficulty} />
          </div>
          <div className="mt-3 flex flex-wrap gap-1.5">{problem.tags.map((t) => <Tag key={t}>{t}</Tag>)}</div>
          <div className="mt-4 flex flex-wrap gap-4 text-xs text-slate-400">
            <span className="inline-flex items-center gap-1.5"><Clock className="h-3.5 w-3.5" /> Time limit {problem.timeLimitMs} ms</span>
            <span className="inline-flex items-center gap-1.5"><Cpu className="h-3.5 w-3.5" /> Memory {problem.memoryLimitMb} MB</span>
            <span>{problem.acceptance}% acceptance · {problem.solved.toLocaleString()} solved</span>
          </div>
          <p className="mt-6 leading-relaxed text-slate-300">{problem.description}</p>
          <h2 className="mt-7 font-bold text-white">Input format</h2>
          <p className="mt-1 text-sm leading-relaxed text-slate-400">{problem.inputFormat}</p>
          <h2 className="mt-5 font-bold text-white">Output format</h2>
          <p className="mt-1 text-sm leading-relaxed text-slate-400">{problem.outputFormat}</p>
          <h2 className="mt-7 font-bold text-white">Examples</h2>
          <div className="mt-3 space-y-3">
            {problem.examples.map((ex, i) => (
              <div key={i} className="rounded-xl bg-black/40 p-4 ring-1 ring-white/10">
                <p className="text-xs font-bold uppercase tracking-wide text-slate-500">Example {i + 1}</p>
                <p className="mt-2 text-xs font-semibold text-slate-400">Input</p>
                <pre className="mt-1 overflow-x-auto font-mono text-sm text-slate-200">{ex.input}</pre>
                <p className="mt-3 text-xs font-semibold text-slate-400">Output</p>
                <pre className="mt-1 overflow-x-auto font-mono text-sm text-emerald-300">{ex.output}</pre>
                {ex.explanation && <p className="mt-2 text-sm text-slate-400">{ex.explanation}</p>}
              </div>
            ))}
          </div>
          <h2 className="mt-7 font-bold text-white">Constraints</h2>
          <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-slate-400">
            {problem.constraints.map((c) => <li key={c} className="font-mono">{c}</li>)}
          </ul>
        </Card>

        {/* Right: editor + verdict */}
        <div className="flex min-w-0 flex-col gap-5">
          <Card className="overflow-hidden">
            <div className="flex flex-wrap items-center gap-3 border-b border-white/10 bg-white/[0.04] px-4 py-3">
              <select value={language} onChange={(e) => setLanguage(e.target.value as Language)} aria-label="Language"
                className="rounded-lg border border-white/15 bg-panel px-3 py-2 text-sm font-semibold text-white outline-none focus:border-brand-400">
                {LANGS.map((l) => <option key={l.value} value={l.value}>{l.label}</option>)}
              </select>
              <span className="inline-flex items-center gap-1.5 text-xs text-slate-500">
                <Save className="h-3.5 w-3.5" /> {savedAt ? `Autosaved ${savedAt}` : "Autosave on"}
              </span>
              <div className="ml-auto flex gap-2">
                <button onClick={reset} className="rounded-lg border border-white/15 bg-white/5 p-2 text-slate-300 transition hover:bg-white/10" title="Reset to starter code">
                  <RotateCcw className="h-4 w-4" />
                </button>
                <button onClick={() => judge("run")} disabled={busy !== null} className={`${ghostBtn} px-4 py-2`}>
                  {busy === "run" ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />} Run
                </button>
                <button onClick={() => judge("submit")} disabled={busy !== null} className={`${primaryBtn} px-4 py-2`}>
                  {busy === "submit" ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />} Submit
                </button>
              </div>
            </div>
            <div className="h-[52vh] min-h-[340px]">
              <Editor
                height="100%"
                language={LANGS.find((l) => l.value === language)?.monaco}
                theme="vs-dark"
                value={code}
                onChange={(v) => setCode(v ?? "")}
                options={{ fontSize: 14, minimap: { enabled: false }, automaticLayout: true, scrollBeyondLastLine: false, tabSize: 4, padding: { top: 14 } }}
              />
            </div>
            <p className="border-t border-white/10 px-4 py-2.5 text-xs text-slate-500">
              <strong className="text-slate-300">Run</strong> checks public tests only. <strong className="text-slate-300">Submit</strong> judges against hidden tests and records your score.
            </p>
          </Card>

          {result && (
            <Card className="p-6">
              <div className="flex flex-wrap items-center gap-3">
                <h2 className="font-bold text-white">{resultKind === "run" ? "Public test results" : "Submission verdict"}</h2>
                <VerdictBadge verdict={result.verdict} />
                <span className="ml-auto text-sm text-slate-400">
                  Score <strong className="text-white">{result.score}/100</strong> · {result.runtimeMs} ms · {(result.memoryKb / 1024).toFixed(1)} MB
                </span>
              </div>
              {result.message && <p className="mt-3 rounded-lg bg-amber-400/10 px-3 py-2 text-xs text-amber-200 ring-1 ring-amber-400/30">{result.message}</p>}
              <div className="mt-4 space-y-2.5">
                {result.tests.map((t) => (
                  <div key={t.name} className="rounded-xl bg-white/[0.04] p-4 ring-1 ring-white/10">
                    <p className={`flex items-center gap-2 text-sm font-semibold ${t.passed ? "text-emerald-300" : "text-rose-300"}`}>
                      {t.passed ? <CheckCircle2 className="h-4 w-4" /> : <XCircle className="h-4 w-4" />}
                      {t.name} — {t.passed ? "Passed" : "Failed"} <span className="font-normal text-slate-500">({t.runtimeMs} ms)</span>
                    </p>
                    {!t.passed && (
                      <div className="mt-2 grid gap-2 font-mono text-xs text-slate-300 sm:grid-cols-3">
                        <div><p className="mb-1 font-sans font-semibold text-slate-500">Input</p><pre className="overflow-x-auto rounded bg-black/40 p-2">{t.input}</pre></div>
                        <div><p className="mb-1 font-sans font-semibold text-slate-500">Expected</p><pre className="overflow-x-auto rounded bg-black/40 p-2">{t.expected}</pre></div>
                        <div><p className="mb-1 font-sans font-semibold text-slate-500">Your output</p><pre className="overflow-x-auto rounded bg-black/40 p-2">{t.actual}</pre></div>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
