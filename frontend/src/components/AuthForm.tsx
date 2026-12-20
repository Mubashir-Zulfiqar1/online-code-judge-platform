"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";
import { Code2, Loader2, ShieldCheck } from "lucide-react";
import { login, register } from "@/lib/api";
import { Role } from "@/lib/demo";
import { Card, DemoBanner, ghostBtn, inputCls, labelCls, primaryBtn } from "./ui";

export default function AuthForm({ mode, role = "student" }: { mode: "login" | "register"; role?: Role }) {
  const router = useRouter();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [demo, setDemo] = useState(false);
  const isAdmin = role === "admin";
  const dest = isAdmin ? "/admin" : "/dashboard";

  async function submit(e: FormEvent) {
    e.preventDefault(); setBusy(true);
    const result = mode === "register" ? await register(name, email, password) : await login(email, password, role);
    setBusy(false);
    if (result.demo) { setDemo(true); setTimeout(() => router.push(dest), 900); }
    else router.push(dest);
  }
  async function demoLogin() {
    setBusy(true);
    const result = await login(`${role}@demo.local`, "demo-password", role);
    setBusy(false);
    if (result.demo) { setDemo(true); setTimeout(() => router.push(dest), 900); }
    else router.push(dest);
  }
  return (
    <div className="mx-auto flex max-w-md flex-col px-4 py-16">
      <div className="mb-6 text-center">
        <span className="mx-auto grid h-14 w-14 place-items-center rounded-2xl bg-gradient-to-br from-brand-600 to-cyan-500 shadow-glow">
          {isAdmin ? <ShieldCheck className="h-7 w-7 text-white" /> : <Code2 className="h-7 w-7 text-white" />}
        </span>
        <h1 className="mt-4 text-3xl font-extrabold tracking-tight text-white">
          {isAdmin ? "Admin sign in" : mode === "register" ? "Create your account" : "Welcome back"}
        </h1>
        <p className="mt-1 text-sm text-slate-400">
          {isAdmin ? "Restricted area — administrators only." : mode === "register" ? "Start solving problems in minutes." : "Sign in to continue solving."}
        </p>
      </div>
      <DemoBanner show={demo} />
      <Card className="p-7">
        <form onSubmit={submit} className="space-y-4">
          {mode === "register" && (
            <div><label className={labelCls} htmlFor="name">Full name</label>
              <input id="name" required value={name} onChange={(e) => setName(e.target.value)} placeholder="Your name" className={inputCls} /></div>
          )}
          <div><label className={labelCls} htmlFor="email">Email</label>
            <input id="email" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} placeholder="you@university.edu" className={inputCls} /></div>
          <div><label className={labelCls} htmlFor="password">Password</label>
            <input id="password" type="password" required minLength={6} value={password} onChange={(e) => setPassword(e.target.value)} placeholder="••••••••" className={inputCls} /></div>
          <button type="submit" disabled={busy} className={`${primaryBtn} w-full`}>
            {busy && <Loader2 className="h-4 w-4 animate-spin" />}
            {mode === "register" ? "Create account" : "Sign in"}
          </button>
        </form>
        <div className="my-5 flex items-center gap-3 text-xs text-slate-500"><span className="h-px flex-1 bg-white/10" />or<span className="h-px flex-1 bg-white/10" /></div>
        <button onClick={demoLogin} disabled={busy} className={`${ghostBtn} w-full`}>
          Continue as demo {role}
        </button>
        <p className="mt-3 text-center text-xs text-slate-500">Demo login works even when the backend is offline; it is clearly labelled demo mode.</p>
      </Card>
      <p className="mt-6 text-center text-sm text-slate-400">
        {mode === "register"
          ? <>Already have an account? <Link href="/login" className="font-semibold text-brand-400 hover:text-brand-100">Sign in</Link></>
          : isAdmin
            ? <>Not an admin? <Link href="/login" className="font-semibold text-brand-400 hover:text-brand-100">Student sign in</Link></>
            : <>New here? <Link href="/register" className="font-semibold text-brand-400 hover:text-brand-100">Create account</Link> · <Link href="/admin/login" className="font-semibold text-brand-400 hover:text-brand-100">Admin</Link></>}
      </p>
    </div>
  );
}
