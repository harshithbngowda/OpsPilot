"use client";

import React from "react";
import { AlertCircle, CheckCircle2, Clock, ShieldAlert, XCircle } from "lucide-react";

const STATUS_STYLES: Record<string, string> = {
  healthy: "bg-emerald-500/10 text-emerald-400 border-emerald-500/30",
  running: "bg-emerald-500/10 text-emerald-400 border-emerald-500/30",
  resolved: "bg-emerald-500/10 text-emerald-400 border-emerald-500/30",
  RECOVERED: "bg-emerald-500/10 text-emerald-400 border-emerald-500/30",
  EXECUTED: "bg-emerald-500/10 text-emerald-400 border-emerald-500/30",
  indexed: "bg-emerald-500/10 text-emerald-400 border-emerald-500/30",
  success: "bg-emerald-500/10 text-emerald-400 border-emerald-500/30",
  completed: "bg-emerald-500/10 text-emerald-400 border-emerald-500/30",
  investigated: "bg-blue-500/10 text-blue-400 border-blue-500/30",

  awaiting_approval: "bg-amber-500/10 text-amber-300 border-amber-500/30",
  PENDING: "bg-amber-500/10 text-amber-300 border-amber-500/30",
  queued: "bg-slate-500/15 text-slate-300 border-slate-500/30",
  investigating: "bg-blue-500/10 text-blue-300 border-blue-500/30",
  EXECUTING: "bg-blue-500/10 text-blue-300 border-blue-500/30",
  PARTIALLY_RECOVERED: "bg-amber-500/10 text-amber-300 border-amber-500/30",
  degraded: "bg-amber-500/10 text-amber-300 border-amber-500/30",

  unhealthy: "bg-rose-500/10 text-rose-400 border-rose-500/30",
  exited: "bg-rose-500/10 text-rose-400 border-rose-500/30",
  stopped: "bg-rose-500/10 text-rose-400 border-rose-500/30",
  failed: "bg-rose-500/10 text-rose-400 border-rose-500/30",
  error: "bg-rose-500/10 text-rose-400 border-rose-500/30",
  denied: "bg-rose-500/10 text-rose-400 border-rose-500/30",
  REJECTED: "bg-rose-500/10 text-rose-400 border-rose-500/30",
  rejected: "bg-rose-500/10 text-rose-400 border-rose-500/30",
  EXPIRED: "bg-slate-500/15 text-slate-400 border-slate-600/40",
  NOT_RECOVERED: "bg-rose-500/10 text-rose-400 border-rose-500/30",
  VERIFICATION_FAILED: "bg-rose-500/10 text-rose-400 border-rose-500/30",
  verification_failed: "bg-rose-500/10 text-rose-400 border-rose-500/30",
  EXECUTION_FAILED: "bg-rose-500/10 text-rose-400 border-rose-500/30",
};

export function StatusBadge({ status }: { status: string | null | undefined }) {
  const val = status || "unknown";
  const cls = STATUS_STYLES[val] || "bg-slate-500/15 text-slate-300 border-slate-600/40";

  let Icon = AlertCircle;
  if (
    ["healthy", "running", "resolved", "RECOVERED", "EXECUTED", "indexed", "success", "completed"].includes(
      val,
    )
  ) {
    Icon = CheckCircle2;
  } else if (["awaiting_approval", "PENDING", "queued", "investigating", "EXECUTING"].includes(val)) {
    Icon = Clock;
  } else if (["denied", "REJECTED", "rejected"].includes(val)) {
    Icon = ShieldAlert;
  } else if (
    ["unhealthy", "exited", "stopped", "failed", "error", "NOT_RECOVERED", "VERIFICATION_FAILED", "verification_failed"].includes(
      val,
    )
  ) {
    Icon = XCircle;
  }

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded border px-2 py-0.5 text-xs font-medium tracking-wide ${cls}`}
    >
      <Icon className="h-3 w-3 shrink-0" />
      <span>{val}</span>
    </span>
  );
}
