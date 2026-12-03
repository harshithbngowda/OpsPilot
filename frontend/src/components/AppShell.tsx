"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Activity,
  BookOpen,
  Bot,
  Cpu,
  History,
  LayoutDashboard,
  Menu,
  Server,
  Settings,
  ShieldCheck,
  X,
} from "lucide-react";
import { api } from "@/lib/api";
import type { BackendHealthResponse, LLMStatusResponse } from "@/lib/types";

const NAV_ITEMS = [
  { href: "/", label: "Overview", icon: LayoutDashboard },
  { href: "/investigations", label: "AI Investigation", icon: Bot },
  { href: "/approvals", label: "Approvals", icon: ShieldCheck },
  { href: "/infrastructure", label: "Infrastructure", icon: Server },
  { href: "/knowledge", label: "Knowledge Base", icon: BookOpen },
  { href: "/history", label: "Incident History", icon: History },
  { href: "/settings", label: "Settings", icon: Settings },
];

function getPageTitle(pathname: string): string {
  if (pathname === "/") return "Operational Overview";
  const match = NAV_ITEMS.find((item) => item.href !== "/" && pathname.startsWith(item.href));
  return match ? match.label : "OpsPilot";
}

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [health, setHealth] = useState<BackendHealthResponse | null>(null);
  const [llm, setLlm] = useState<LLMStatusResponse | null>(null);
  const [backendError, setBackendError] = useState(false);

  useEffect(() => {
    let active = true;
    const loadStatus = async () => {
      try {
        const [h, l] = await Promise.all([api.getHealth(), api.getLLMStatus()]);
        if (!active) return;
        setHealth(h);
        setLlm(l);
        setBackendError(false);
      } catch {
        if (!active) return;
        setBackendError(true);
      }
    };
    loadStatus();
    const timer = setInterval(loadStatus, 30000);
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, []);

  const title = getPageTitle(pathname);

  return (
    <div className="min-h-screen bg-canvas text-slate-200 flex">
      {/* Mobile overlay */}
      {mobileOpen && (
        <div
          className="fixed inset-0 z-30 bg-black/60 lg:hidden"
          onClick={() => setMobileOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 w-60 border-r border-border bg-panel flex flex-col transition-transform lg:static lg:translate-x-0 ${
          mobileOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="h-14 px-4 border-b border-border flex items-center justify-between">
          <Link href="/" className="flex items-center gap-2.5">
            <div className="h-7 w-7 rounded bg-accent/15 border border-accent/40 flex items-center justify-center text-accent">
              <Activity className="h-4 w-4" />
            </div>
            <div>
              <div className="text-sm font-semibold tracking-tight text-slate-100">OpsPilot</div>
              <div className="text-[10px] uppercase tracking-wider text-slate-400">
                Local SRE Control
              </div>
            </div>
          </Link>
          <button
            type="button"
            aria-label="Close navigation"
            className="lg:hidden text-slate-400 hover:text-slate-200"
            onClick={() => setMobileOpen(false)}
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav aria-label="Primary Navigation" className="flex-1 p-3 space-y-1">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active =
              item.href === "/" ? pathname === "/" : pathname.startsWith(item.href);
            return (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setMobileOpen(false)}
                className={`flex items-center gap-2.5 rounded px-3 py-2 text-sm font-medium transition-colors ${
                  active
                    ? "bg-accent/15 text-blue-300 border border-accent/30"
                    : "text-slate-400 hover:text-slate-200 hover:bg-elevated border border-transparent"
                }`}
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span>{item.label}</span>
              </Link>
            );
          })}
        </nav>

        <div className="p-3 border-t border-border text-xs text-slate-500 space-y-1">
          <div className="flex items-center justify-between">
            <span>Mode</span>
            <span className="text-slate-300 font-mono">Local-First</span>
          </div>
          <div className="flex items-center justify-between">
            <span>Scope</span>
            <span className="text-slate-300 font-mono">opspilot-lab</span>
          </div>
        </div>
      </aside>

      {/* Main Column */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="h-14 border-b border-border bg-panel/70 backdrop-blur px-4 lg:px-6 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3 min-w-0">
            <button
              type="button"
              aria-label="Open navigation"
              className="lg:hidden p-1.5 rounded border border-border text-slate-300 hover:bg-elevated"
              onClick={() => setMobileOpen(true)}
            >
              <Menu className="h-4 w-4" />
            </button>
            <h1 className="text-sm lg:text-base font-semibold text-slate-100 truncate">{title}</h1>
          </div>

          <div className="flex items-center gap-3 text-xs">
            {/* Backend Status */}
            <div className="flex items-center gap-1.5 rounded border border-border bg-elevated px-2.5 py-1">
              <span
                className={`h-2 w-2 rounded-full ${
                  backendError
                    ? "bg-rose-400"
                    : health?.status === "healthy"
                      ? "bg-emerald-400"
                      : "bg-amber-400"
                }`}
              />
              <span className="text-slate-400">API:</span>
              <span className="font-medium text-slate-200">
                {backendError ? "Offline" : health?.status || "Checking"}
              </span>
            </div>

            {/* Ollama Model Status */}
            <div className="hidden sm:flex items-center gap-1.5 rounded border border-border bg-elevated px-2.5 py-1">
              <Cpu className="h-3.5 w-3.5 text-slate-400" />
              <span className="text-slate-400">LLM:</span>
              <span className="font-mono text-slate-200">
                {llm
                  ? llm.model_available
                    ? llm.configured_model
                    : "Unavailable"
                  : "Checking"}
              </span>
            </div>

            {/* MCP Status */}
            <div className="hidden md:flex items-center gap-1.5 rounded border border-border bg-elevated px-2.5 py-1">
              <span className="text-slate-400">MCP:</span>
              <span className="font-mono text-slate-200">
                {health ? `${health.mcp_tool_count} tools` : "--"}
              </span>
            </div>
          </div>
        </header>

        <main className="flex-1 p-4 lg:p-6 max-w-7xl w-full mx-auto">{children}</main>
      </div>
    </div>
  );
}
