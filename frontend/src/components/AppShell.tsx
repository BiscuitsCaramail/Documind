import {
  Bell,
  FileText,
  LayoutDashboard,
  ListChecks,
  Lock,
  MessageSquareText,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";
import type { ReactNode } from "react";
import { NavLink } from "react-router-dom";

import { BrandMark } from "./Brand";

interface NavItem {
  label: string;
  icon: LucideIcon;
  to?: string;
  hint?: string;
}

const navItems: NavItem[] = [
  { label: "Overview", icon: LayoutDashboard, to: "/" },
  { label: "Documents", icon: FileText, hint: "v1.0" },
  { label: "Tasks", icon: ListChecks, hint: "v1.0" },
  { label: "AI Chat", icon: MessageSquareText, hint: "v1.1" },
  { label: "Notifications", icon: Bell, hint: "v1.2" },
];

export function AppShell({ children }: { children: ReactNode }) {
  return (
    <div className="min-h-screen">
      <aside className="fixed inset-y-0 left-0 z-40 hidden w-[272px] flex-col border-r border-white/5 bg-ink lg:flex">
        <div className="flex items-center gap-3 px-6 pb-6 pt-7">
          <BrandMark className="size-10 shrink-0" />
          <div className="min-w-0">
            <p className="text-[15px] font-semibold tracking-tight text-white">
              DocuMind <span className="text-lime">AI</span>
            </p>
            <p className="mt-0.5 font-mono text-[9px] uppercase tracking-[0.2em] text-white/35">
              Document intelligence
            </p>
          </div>
        </div>

        <nav className="flex-1 overflow-y-auto px-4 pt-2">
          <p className="px-3 pb-3 font-mono text-[10px] uppercase tracking-[0.22em] text-white/30">
            Workspace
          </p>

          <div className="space-y-1">
            {navItems.map((item) => {
              const Icon = item.icon;

              if (item.to) {
                return (
                  <NavLink
                    key={item.label}
                    to={item.to}
                    end
                    className={({ isActive }) =>
                      `flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm transition-colors ${
                        isActive
                          ? "bg-lime font-medium text-ink"
                          : "text-white/60 hover:bg-white/5 hover:text-white"
                      }`
                    }
                  >
                    <Icon size={17} strokeWidth={1.8} aria-hidden="true" />
                    <span>{item.label}</span>
                  </NavLink>
                );
              }

              return (
                <div
                  key={item.label}
                  aria-disabled="true"
                  className="flex cursor-not-allowed items-center justify-between gap-3 rounded-xl px-3 py-2.5 text-sm text-white/30"
                >
                  <span className="flex items-center gap-3">
                    <Icon size={17} strokeWidth={1.8} aria-hidden="true" />
                    {item.label}
                  </span>
                  <span className="flex items-center gap-1.5">
                    <span className="rounded border border-white/10 px-1.5 py-0.5 font-mono text-[9px] uppercase tracking-wide">
                      {item.hint}
                    </span>
                    <Lock size={11} aria-hidden="true" />
                  </span>
                </div>
              );
            })}
          </div>

        </nav>

        <div className="px-4 pb-4">
          <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-4">
            <p className="font-mono text-[9px] uppercase tracking-[0.2em] text-white/35">
              Environment
            </p>
            <div className="mt-2 flex items-center justify-between gap-2">
              <span className="text-[13px] text-white/80">Local development</span>
              <span className="rounded bg-lime/15 px-1.5 py-0.5 font-mono text-[10px] text-lime">
                dev
              </span>
            </div>
            <p className="mt-3 text-[11px] leading-relaxed text-white/35">
              Docker Compose
              <br />
              PostgreSQL 16 · Redis 7 · S3Mock
            </p>
          </div>
        </div>

        <div className="border-t border-white/5 px-6 py-5">
          <p className="font-mono text-[10px] uppercase tracking-[0.18em] text-white/25">
            DocuMind AI v0.1.0
          </p>
          <p className="mt-1 text-[11px] text-white/30">Phase 3 of 8 · Document storage</p>
        </div>
      </aside>

      <div className="lg:pl-[272px]">
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between border-b border-line bg-paper/90 px-5 backdrop-blur-md lg:hidden">
          <div className="flex items-center gap-2.5">
            <BrandMark className="size-8" />
            <span className="text-sm font-semibold tracking-tight">
              DocuMind <span className="text-moss">AI</span>
            </span>
          </div>
          <span className="rounded-full border border-line bg-white px-2.5 py-1 font-mono text-[10px] uppercase tracking-[0.16em] text-muted">
            Phase 3 / 8
          </span>
        </header>

        {children}
      </div>
    </div>
  );
}
