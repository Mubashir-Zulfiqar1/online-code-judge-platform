"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { BarChart3, BookOpen, LayoutDashboard, ListChecks, Settings, ShieldCheck, Users } from "lucide-react";

const ITEMS = [
  { href: "/dashboard", label: "Overview", icon: LayoutDashboard },
  { href: "/problems", label: "Problems", icon: BookOpen },
  { href: "/teacher", label: "Teacher studio", icon: ListChecks },
  { href: "/admin", label: "Admin console", icon: ShieldCheck },
];
export default function Sidebar() {
  const pathname = usePathname();
  return (
    <aside className="hidden w-60 shrink-0 lg:block">
      <div className="sticky top-24 space-y-1 rounded-2xl border border-white/10 bg-panel/80 p-3 shadow-card">
        <p className="px-3 pb-2 pt-1 text-xs font-bold uppercase tracking-widest text-slate-500">Workspace</p>
        {ITEMS.map(({ href, label, icon: Icon }) => (
          <Link key={href} href={href}
            className={`flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition ${pathname.startsWith(href) ? "bg-gradient-to-r from-brand-600/80 to-cyan-500/60 text-white shadow-glow" : "text-slate-300 hover:bg-white/5 hover:text-white"}`}>
            <Icon className="h-4 w-4" /> {label}
          </Link>
        ))}
        <div className="mt-4 rounded-xl bg-white/5 p-3 text-xs leading-relaxed text-slate-400 ring-1 ring-white/10">
          <p className="mb-1 flex items-center gap-1.5 font-semibold text-slate-200"><BarChart3 className="h-3.5 w-3.5" /> Judge status</p>
          Workers run Python, C++ and Java in isolated containers with per-problem time and memory limits.
          <p className="mt-2 flex items-center gap-1.5"><Users className="h-3.5 w-3.5" /> Roles: student · teacher · admin</p>
          <p className="mt-1 flex items-center gap-1.5"><Settings className="h-3.5 w-3.5" /> API via NEXT_PUBLIC_API_URL</p>
        </div>
      </div>
    </aside>
  );
}
