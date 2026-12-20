"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { Activity, ListOrdered, Save, Settings, ShieldCheck, Users } from "lucide-react";
import { API_URL, getQueue, getUsers } from "@/lib/api";
import { DEMO_QUEUE, DEMO_USERS } from "@/lib/demo";
import Sidebar from "@/components/Sidebar";
import { Card, DemoBanner, Tag, inputCls, labelCls, primaryBtn } from "@/components/ui";

type Tab = "users" | "queue" | "settings";
export default function AdminPage() {
  const [tab, setTab] = useState<Tab>("users");
  const [users, setUsers] = useState(DEMO_USERS);
  const [queue, setQueue] = useState(DEMO_QUEUE);
  const [demo, setDemo] = useState(false);
  const [notice, setNotice] = useState("");
  const [settings, setSettings] = useState({ siteName: "CodeJudge v2", registrationOpen: true, defaultTimeLimitMs: 2000, defaultMemoryLimitMb: 256, maxQueueSize: 100 });
  useEffect(() => {
    Promise.all([getUsers(), getQueue()]).then(([u, q]) => { setUsers(u.data); setQueue(q.data); setDemo(u.demo || q.demo); });
  }, []);
  const tabs: { id: Tab; label: string; icon: typeof Users }[] = [
    { id: "users", label: "Users", icon: Users },
    { id: "queue", label: "Judge queue", icon: ListOrdered },
    { id: "settings", label: "Settings", icon: Settings },
  ];
  return (
    <div className="mx-auto flex max-w-7xl gap-6 px-4 py-10 sm:px-6">
      <Sidebar />
      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="flex items-center gap-2.5 text-3xl font-extrabold tracking-tight text-white">
              <ShieldCheck className="h-7 w-7 text-brand-400" /> Admin console
            </h1>
            <p className="mt-1 text-slate-400">Manage users, monitor the judge queue and configure the platform.</p>
          </div>
          <Link href="/admin/login" className="rounded-xl border border-white/15 bg-white/5 px-4 py-2 text-sm font-semibold text-white hover:bg-white/10">Admin sign in</Link>
        </div>
        <div className="mt-6"><DemoBanner show={demo} /></div>
        <div className="grid gap-4 sm:grid-cols-3">
          {[
            { label: "Registered users", value: users.length },
            { label: "Jobs in queue", value: queue.length },
            { label: "API endpoint", value: API_URL.replace(/^https?:\/\//, "") },
          ].map((s) => (
            <Card key={s.label} className="p-5">
              <p className="truncate text-2xl font-extrabold text-white">{s.value}</p>
              <p className="text-sm text-slate-400">{s.label}</p>
            </Card>
          ))}
        </div>
        <div className="mt-6 flex gap-1.5">
          {tabs.map(({ id, label, icon: Icon }) => (
            <button key={id} onClick={() => setTab(id)}
              className={`inline-flex items-center gap-2 rounded-xl px-4 py-2.5 text-sm font-semibold transition ${tab === id ? "bg-gradient-to-r from-brand-600 to-cyan-500 text-white shadow-glow" : "border border-white/15 bg-white/5 text-slate-300 hover:bg-white/10"}`}>
              <Icon className="h-4 w-4" /> {label}
            </button>
          ))}
        </div>

        {tab === "users" && (
          <Card className="mt-5 overflow-hidden">
            <div className="divide-y divide-white/5">
              {users.map((u) => (
                <div key={u.id} className="flex flex-wrap items-center gap-3 px-6 py-4">
                  <span className="grid h-10 w-10 place-items-center rounded-full bg-gradient-to-br from-brand-500 to-cyan-500 text-sm font-bold text-white">{u.name.charAt(0)}</span>
                  <div className="min-w-0 flex-1">
                    <p className="truncate font-semibold text-white">{u.name}</p>
                    <p className="truncate text-xs text-slate-500">{u.email} · {u.submissions} submissions</p>
                  </div>
                  <Tag>{u.role}</Tag>
                  <span className="rounded-full bg-emerald-500/15 px-2.5 py-0.5 text-xs font-semibold text-emerald-300 ring-1 ring-emerald-400/30">{u.status}</span>
                </div>
              ))}
            </div>
          </Card>
        )}
        {tab === "queue" && (
          <Card className="mt-5 overflow-hidden">
            <h2 className="flex items-center gap-2 border-b border-white/10 px-6 py-4 font-bold text-white"><Activity className="h-4 w-4 text-cyan-300" /> Judge worker queue</h2>
            <div className="divide-y divide-white/5">
              {queue.map((j) => (
                <div key={j.id} className="flex flex-wrap items-center gap-3 px-6 py-4 text-sm">
                  <span className="font-mono text-slate-400">{j.id}</span>
                  <span className="min-w-0 flex-1 truncate font-semibold text-white">{j.problem}</span>
                  <Tag>{j.language}</Tag>
                  <span className={j.status === "Running" ? "font-semibold text-cyan-300" : "text-amber-300"}>{j.status}</span>
                  <span className="text-slate-500">waited {j.waited}</span>
                </div>
              ))}
              {queue.length === 0 && <p className="px-6 py-8 text-sm text-slate-500">Queue is empty.</p>}
            </div>
          </Card>
        )}
        {tab === "settings" && (
          <Card className="mt-5 max-w-2xl p-7">
            <h2 className="font-bold text-white">Platform settings</h2>
            {notice && <p className="mt-4 rounded-lg bg-emerald-400/10 px-3 py-2 text-sm text-emerald-200 ring-1 ring-emerald-400/30">{notice}</p>}
            <div className="mt-5 space-y-4">
              <div><label className={labelCls}>Site name</label>
                <input value={settings.siteName} onChange={(e) => setSettings({ ...settings, siteName: e.target.value })} className={inputCls} /></div>
              <label className="flex items-center justify-between rounded-xl bg-white/[0.04] px-4 py-3 ring-1 ring-white/10">
                <span className="text-sm font-medium text-slate-200">Open registration</span>
                <input type="checkbox" checked={settings.registrationOpen} onChange={(e) => setSettings({ ...settings, registrationOpen: e.target.checked })} className="h-5 w-5 accent-indigo-500" />
              </label>
              <div className="grid gap-4 sm:grid-cols-3">
                <div><label className={labelCls}>Default time (ms)</label>
                  <input type="number" value={settings.defaultTimeLimitMs} onChange={(e) => setSettings({ ...settings, defaultTimeLimitMs: Number(e.target.value) })} className={inputCls} /></div>
                <div><label className={labelCls}>Default memory (MB)</label>
                  <input type="number" value={settings.defaultMemoryLimitMb} onChange={(e) => setSettings({ ...settings, defaultMemoryLimitMb: Number(e.target.value) })} className={inputCls} /></div>
                <div><label className={labelCls}>Max queue size</label>
                  <input type="number" value={settings.maxQueueSize} onChange={(e) => setSettings({ ...settings, maxQueueSize: Number(e.target.value) })} className={inputCls} /></div>
              </div>
              <button onClick={() => setNotice(demo ? "Demo mode: settings kept locally only — backend unreachable." : "Settings saved.")}
                className={`${primaryBtn} w-full`}><Save className="h-4 w-4" /> Save settings</button>
            </div>
          </Card>
        )}
      </div>
    </div>
  );
}
