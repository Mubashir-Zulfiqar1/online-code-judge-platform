import type { Metadata } from "next";
import "./globals.css";
import Navbar from "@/components/Navbar";

export const metadata: Metadata = {
  title: "CodeJudge v2 — Online Code Judge",
  description: "Solve programming problems in Python, C++ and Java with instant judging, hidden tests and teacher tools.",
};
export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <div className="pointer-events-none fixed inset-0 -z-10 bg-hero-glow" />
        <Navbar />
        <main className="min-h-[calc(100vh-4rem)]">{children}</main>
        <footer className="border-t border-white/10 py-8">
          <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-3 px-6 text-sm text-slate-500 sm:flex-row">
            <p>CodeJudge v2 · Next.js + FastAPI + PostgreSQL + Redis</p>
            <p>Python · C++ · Java · isolated judge workers</p>
          </div>
        </footer>
      </body>
    </html>
  );
}
