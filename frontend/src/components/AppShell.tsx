import {
  Bell,
  FileText,
  LayoutDashboard,
  ListChecks,
  LogOut,
  Menu,
  MessageSquareText,
  Server,
  X,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";
import { useEffect, useState } from "react";
import { NavLink, Outlet, useLocation } from "react-router-dom";

import { useAuth } from "../context/AuthContext";
import { useUnreadNotifications } from "../hooks/useUnreadNotifications";
import { initials } from "../lib/format";
import { BrandMark } from "./Brand";

interface NavItem {
  label: string;
  icon: LucideIcon;
  to?: string;
  end?: boolean;
  hint?: string;
}

const navItems: NavItem[] = [
  { label: "Dashboard", icon: LayoutDashboard, to: "/", end: true },
  { label: "Documents", icon: FileText, to: "/documents" },
  { label: "Tasks", icon: ListChecks, to: "/tasks" },
  { label: "System health", icon: Server, to: "/system" },
  { label: "AI Chat", icon: MessageSquareText, hint: "v1.1" },
  { label: "Notifications", icon: Bell, to: "/notifications" },
];

function SidebarContent({ onNavigate }: { onNavigate?: () => void }) {
  const { user, logout } = useAuth();
  const unreadQuery = useUnreadNotifications();
  const unreadCount = unreadQuery.data?.unread_count ?? 0;

  return (
    <>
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
                  end={item.end}
                  onClick={onNavigate}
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
                  {item.label === "Notifications" && unreadCount > 0 && (
                    <span className="ml-auto rounded-full bg-danger px-1.5 py-0.5 font-mono text-[9px] font-semibold leading-none text-white">
                      {unreadCount > 99 ? "99+" : unreadCount}
                    </span>
                  )}
                </NavLink>
              );
            }

            return (
              <div
                key={item.label}
                aria-disabled="true"
                className="flex cursor-not-allowed items-center justify-between gap-3 rounded-xl px-3 py-2.5 text-sm text-white/25"
              >
                <span className="flex items-center gap-3">
                  <Icon size={17} strokeWidth={1.8} aria-hidden="true" />
                  {item.label}
                </span>
                <span className="rounded border border-white/10 px-1.5 py-0.5 font-mono text-[9px] uppercase tracking-wide">
                  {item.hint}
                </span>
              </div>
            );
          })}
        </div>
      </nav>

      <div className="px-4 pb-4">
        <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-3.5">
          <div className="flex items-center gap-3">
            <span className="grid size-9 shrink-0 place-items-center rounded-full bg-lime font-mono text-[11px] font-semibold text-ink">
              {user ? initials(user.name) : "?"}
            </span>
            <div className="min-w-0">
              <p className="truncate text-[13px] font-medium text-white/90">{user?.name}</p>
              <p className="truncate text-[11px] text-white/40">{user?.email}</p>
            </div>
          </div>
          <button
            type="button"
            onClick={() => void logout()}
            className="mt-3 flex w-full items-center justify-center gap-2 rounded-xl border border-white/10 py-2 text-[12px] text-white/60 transition-colors hover:bg-white/5 hover:text-white"
          >
            <LogOut size={13} aria-hidden="true" />
            ออกจากระบบ
          </button>
        </div>
      </div>

      <div className="border-t border-white/5 px-6 py-5">
        <p className="font-mono text-[10px] uppercase tracking-[0.18em] text-white/25">
          DocuMind AI v0.1.0
        </p>
        <p className="mt-1 text-[11px] text-white/30">v1.2 · Document, Task & Notification workspace</p>
      </div>
    </>
  );
}

export function AppShell() {
  const [mobileOpen, setMobileOpen] = useState(false);
  const location = useLocation();

  useEffect(() => {
    setMobileOpen(false);
  }, [location.pathname]);

  return (
    <div className="min-h-screen">
      <aside className="fixed inset-y-0 left-0 z-40 hidden w-[272px] flex-col border-r border-white/5 bg-ink lg:flex">
        <SidebarContent />
      </aside>

      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden">
          <div
            className="absolute inset-0 bg-ink/50 backdrop-blur-sm"
            onClick={() => setMobileOpen(false)}
            aria-hidden="true"
          />
          <aside className="animate-rise absolute inset-y-0 left-0 flex w-[280px] flex-col bg-ink">
            <button
              type="button"
              onClick={() => setMobileOpen(false)}
              aria-label="ปิดเมนู"
              className="absolute right-4 top-5 grid size-8 place-items-center rounded-full border border-white/10 text-white/60"
            >
              <X size={15} aria-hidden="true" />
            </button>
            <SidebarContent onNavigate={() => setMobileOpen(false)} />
          </aside>
        </div>
      )}

      <div className="lg:pl-[272px]">
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between border-b border-line bg-paper/90 px-5 backdrop-blur-md lg:hidden">
          <div className="flex items-center gap-2.5">
            <BrandMark className="size-8" />
            <span className="text-sm font-semibold tracking-tight">
              DocuMind <span className="text-moss">AI</span>
            </span>
          </div>
          <button
            type="button"
            onClick={() => setMobileOpen(true)}
            className="grid size-9 place-items-center rounded-full border border-line bg-white text-muted"
            aria-label="เปิดเมนู"
          >
            <Menu size={17} aria-hidden="true" />
          </button>
        </header>

        <Outlet />
      </div>
    </div>
  );
}
