"use client";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { Code2, LogOut, Menu, X } from "lucide-react";
import { clearAuth, getStoredUser } from "@/lib/api";
import { User } from "@/lib/demo";

const LINKS = [
  { href: "/problems", label: "Problems" },
  { href: "/dashboard", label: "Dashboard" },
  { href: "/teacher", label: "Teacher" },
  { href: "/admin", label: "Admin" },
];
export default function Navbar() {
  const pathname = usePathname();
  const router = useRouter();
  const [user, setUser] = useState<User | null>(null);
  const [open, setOpen] = useState(false);
  useEffect(() => {
    const sync = () => setUser(getStoredUser());
    sync();
    window.addEventListener("ocj-auth", sync);
    return () => window.removeEventListener("ocj-auth", sync);
  }, []);
  const logout = () => { clearAuth(); setOpen(false); router.push("/"); };
  return (
    <header className="sticky top-0 z-40 border-b border-white/10 bg-ink/80 backdrop-blur-xl">
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6">
        <Link href="/" className="flex items-center gap-2.5">
          <span className="grid h-9 w-9 place-items-center rounded-xl bg-gradient-to-br from-brand-600 to-cyan-500 shadow-glow">
            <Code2 className="h-5 w-5 text-white" />
          </span>
          <span className="text-base font-bold tracking-tight text-white">CodeJudge <span className="text-brand-400">v2</span></span>
        </Link>
        <nav className="hidden items-center gap-1 md:flex">
          {LINKS.map((l) => (
            <Link key={l.href} href={l.href}
              className={`rounded-lg px-3 py-2 text-sm font-medium transition ${pathname.startsWith(l.href) ? "bg-white/10 text-white" : "text-slate-300 hover:bg-white/5 hover:text-white"}`}>
              {l.label}
            </Link>
          ))}
        </nav>
        <div className="hidden items-center gap-3 md:flex">
          {user ? (
            <>
              <div className="text-right leading-tight">
                <p className="text-sm font-semibold text-white">{user.name}</p>
                <p className="text-xs capitalize text-slate-400">{user.role}</p>
              </div>
              <span className="grid h-9 w-9 place-items-center rounded-full bg-gradient-to-br from-brand-500 to-cyan-500 text-sm font-bold text-white">
                {user.name.charAt(0).toUpperCase()}
              </span>
              <button onClick={logout} className="rounded-lg border border-white/15 bg-white/5 p-2 text-slate-200 transition hover:bg-white/10" aria-label="Log out">
                <LogOut className="h-4 w-4" />
              </button>
            </>
          ) : (
            <>
              <Link href="/login" className="rounded-lg px-3 py-2 text-sm font-semibold text-slate-200 hover:bg-white/5">Sign in</Link>
              <Link href="/register" className="rounded-xl bg-gradient-to-r from-brand-600 to-cyan-500 px-4 py-2 text-sm font-semibold text-white shadow-glow transition hover:brightness-110">Get started</Link>
            </>
          )}
        </div>
        <button className="rounded-lg border border-white/15 p-2 text-white md:hidden" onClick={() => setOpen(!open)} aria-label="Menu">
          {open ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </div>
      {open && (
        <div className="border-t border-white/10 px-4 py-3 md:hidden">
          {LINKS.map((l) => (
            <Link key={l.href} href={l.href} onClick={() => setOpen(false)} className="block rounded-lg px-3 py-2 text-sm text-slate-200 hover:bg-white/5">{l.label}</Link>
          ))}
          {user
            ? <button onClick={logout} className="mt-2 w-full rounded-lg bg-white/10 px-3 py-2 text-left text-sm font-semibold text-white">Log out ({user.name})</button>
            : <Link href="/login" onClick={() => setOpen(false)} className="mt-2 block rounded-lg bg-gradient-to-r from-brand-600 to-cyan-500 px-3 py-2 text-sm font-semibold text-white">Sign in</Link>}
        </div>
      )}
    </header>
  );
}
