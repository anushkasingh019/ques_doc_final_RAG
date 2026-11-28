import { useState } from "react";
import { NavLink } from "react-router-dom";
import {
  FileText,
  History,
  LayoutDashboard,
  Menu,
  RefreshCw,
  X,
} from "lucide-react";
import type { HealthResponse } from "../types/api";

interface HeaderProps {
  health: HealthResponse | null;
  backendConnected: boolean;
  checkingHealth: boolean;
  onRefreshHealth: () => void;
}

export function Header({
  health,
  backendConnected,
  checkingHealth,
  onRefreshHealth,
}: HeaderProps) {
  const [mobileOpen, setMobileOpen] = useState(false);

  const navItems = [
    { to: "/", label: "Dashboard", icon: LayoutDashboard },
    { to: "/documents", label: "Documents", icon: FileText },
    { to: "/history", label: "History", icon: History },
  ];

  const statusText = !backendConnected
    ? "Backend Disconnected"
    : health?.status === "ok"
      ? "All Services Connected"
      : "Backend Connected (Setup Needed)";

  const statusDotClass = !backendConnected
    ? "bg-rose-500"
    : health?.status === "ok"
      ? "bg-emerald-500"
      : "bg-amber-500";

  const statusBadgeClass = !backendConnected
    ? "border-rose-200 bg-rose-50 text-rose-700"
    : health?.status === "ok"
      ? "border-emerald-200 bg-emerald-50 text-emerald-700"
      : "border-amber-200 bg-amber-50 text-amber-800";

  return (
    <header className="sticky top-0 z-30 border-b border-slate-200 bg-white/95 backdrop-blur">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3 sm:px-6 lg:px-8">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-indigo-600 text-white shadow-sm">
            <svg
              viewBox="0 0 24 24"
              fill="none"
              className="h-5 w-5"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
              <polyline points="14 2 14 8 20 8" />
              <path d="M9 14l2 2 4-4" />
            </svg>
          </div>
          <div>
            <h1 className="text-base font-bold tracking-tight text-slate-900 sm:text-lg">
              DocuMind AI
            </h1>
            <p className="hidden text-xs text-slate-500 sm:block">
              Your Intelligent PDF Question Answering Assistant
            </p>
          </div>
        </div>

        <nav className="hidden items-center gap-1 md:flex">
          {navItems.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === "/"}
              className={({ isActive }) =>
                `inline-flex items-center gap-2 rounded-lg px-3 py-2 text-sm font-medium transition-colors ${
                  isActive
                    ? "bg-indigo-50 text-indigo-700"
                    : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                }`
              }
            >
              <Icon className="h-4 w-4" />
              {label}
            </NavLink>
          ))}
        </nav>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={onRefreshHealth}
            title={
              health
                ? `MongoDB: ${health.dependencies.mongodb_connected ? "Connected" : health.dependencies.mongodb_error || "Unavailable"} | NVIDIA Key: ${health.dependencies.nvidia_configured ? "Configured" : "Missing"}`
                : "Click to check backend connection"
            }
            className={`hidden items-center gap-2 rounded-full border px-3 py-1.5 text-xs font-medium transition sm:inline-flex ${statusBadgeClass}`}
          >
            <span className={`h-2 w-2 rounded-full ${statusDotClass}`} />
            <span>{statusText}</span>
            <RefreshCw
              className={`h-3 w-3 opacity-70 ${checkingHealth ? "animate-spin" : ""}`}
            />
          </button>

          <button
            type="button"
            onClick={() => setMobileOpen((prev) => !prev)}
            className="inline-flex items-center justify-center rounded-lg border border-slate-200 p-2 text-slate-600 hover:bg-slate-100 md:hidden"
            aria-label="Toggle navigation menu"
          >
            {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>
      </div>

      {mobileOpen && (
        <div className="border-t border-slate-200 bg-white px-4 py-3 md:hidden">
          <div className="mb-3 flex items-center justify-between">
            <span
              className={`inline-flex items-center gap-2 rounded-full border px-3 py-1 text-xs font-medium ${statusBadgeClass}`}
            >
              <span className={`h-2 w-2 rounded-full ${statusDotClass}`} />
              {statusText}
            </span>
            <button
              type="button"
              onClick={onRefreshHealth}
              className="rounded-lg border border-slate-200 px-2.5 py-1 text-xs text-slate-600 hover:bg-slate-50"
            >
              Refresh
            </button>
          </div>
          <nav className="flex flex-col gap-1">
            {navItems.map(({ to, label, icon: Icon }) => (
              <NavLink
                key={to}
                to={to}
                end={to === "/"}
                onClick={() => setMobileOpen(false)}
                className={({ isActive }) =>
                  `flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm font-medium ${
                    isActive
                      ? "bg-indigo-50 text-indigo-700"
                      : "text-slate-600 hover:bg-slate-100"
                  }`
                }
              >
                <Icon className="h-4 w-4" />
                {label}
              </NavLink>
            ))}
          </nav>
        </div>
      )}
    </header>
  );
}
