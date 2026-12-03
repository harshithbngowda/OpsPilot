"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { AlertTriangle, ArrowRight, RefreshCw, ShieldAlert } from "lucide-react";
import { StatusBadge } from "@/components/StatusBadge";
import { api } from "@/lib/api";
import type {
  IncidentResponse,
  ProjectServicesResponse,
  RemediationProposalResponse,
  ToolExecutionSummary,
} from "@/lib/types";

export default function OverviewPage() {
  const [servicesData, setServicesData] = useState<ProjectServicesResponse | null>(null);
  const [incidents, setIncidents] = useState<IncidentResponse[]>([]);
  const [pendingApprovals, setPendingApprovals] = useState<RemediationProposalResponse[]>([]);
  const [executions, setExecutions] = useState<ToolExecutionSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [svcRes, incRes, appRes, execRes] = await Promise.allSettled([
        api.listServices(),
        api.listIncidents(10),
        api.listPendingApprovals(),
        api.listToolExecutions(10),
      ]);

      if (svcRes.status === "fulfilled") setServicesData(svcRes.value);
      if (incRes.status === "fulfilled") setIncidents(incRes.value);
      if (appRes.status === "fulfilled") setPendingApprovals(appRes.value);
      if (execRes.status === "fulfilled") setExecutions(execRes.value);

      if (
        svcRes.status === "rejected" &&
        incRes.status === "rejected" &&
        appRes.status === "rejected"
      ) {
        setError("Unable to reach OpsPilot backend at configured API URL.");
      }
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const services = servicesData?.services || [];
  const runningCount = services.filter((s) => s.state === "running").length;
  const unhealthyCount = services.filter(
    (s) => s.state !== "running" || s.health === "unhealthy",
  ).length;
  const activeIncidents = incidents.filter(
    (i) => !["resolved", "rejected", "failed"].includes(i.status),
  ).length;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <p className="text-xs text-slate-400">
          Live control-plane telemetry from FastAPI, MCP (`opspilot-lab`), and PostgreSQL.
        </p>
        <button
          type="button"
          onClick={loadData}
          disabled={loading}
          className="inline-flex items-center gap-1.5 rounded border border-border bg-elevated px-3 py-1.5 text-xs font-medium text-slate-200 hover:bg-slate-800 disabled:opacity-50"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
          Refresh
        </button>
      </div>

      {error && (
        <div className="rounded border border-rose-500/40 bg-rose-500/10 p-4 text-sm text-rose-300 flex items-center gap-2.5">
          <AlertTriangle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {pendingApprovals.length > 0 && (
        <div className="rounded border border-amber-500/40 bg-amber-500/10 p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="flex items-center gap-2.5 text-sm text-amber-200">
            <ShieldAlert className="h-4 w-4 text-amber-400 shrink-0" />
            <span>
              <strong>{pendingApprovals.length}</strong> remediation proposal(s) awaiting human
              approval.
            </span>
          </div>
          <Link
            href="/approvals"
            className="inline-flex items-center gap-1.5 rounded bg-amber-500/20 border border-amber-500/40 px-3 py-1.5 text-xs font-medium text-amber-200 hover:bg-amber-500/30"
          >
            Review Approvals <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>
      )}

      {/* KPI Grid */}
      <div className="grid grid-cols-2 lg:grid-cols-5 gap-3">
        <div className="rounded border border-border bg-panel p-4">
          <div className="text-xs text-slate-400">Lab Services</div>
          <div className="mt-1 text-2xl font-semibold text-slate-100 font-mono">
            {servicesData ? services.length : "--"}
          </div>
        </div>
        <div className="rounded border border-border bg-panel p-4">
          <div className="text-xs text-slate-400">Running</div>
          <div className="mt-1 text-2xl font-semibold text-emerald-400 font-mono">
            {servicesData ? runningCount : "--"}
          </div>
        </div>
        <div className="rounded border border-border bg-panel p-4">
          <div className="text-xs text-slate-400">Unhealthy / Stopped</div>
          <div
            className={`mt-1 text-2xl font-semibold font-mono ${
              unhealthyCount > 0 ? "text-rose-400" : "text-slate-100"
            }`}
          >
            {servicesData ? unhealthyCount : "--"}
          </div>
        </div>
        <div className="rounded border border-border bg-panel p-4">
          <div className="text-xs text-slate-400">Active Incidents</div>
          <div className="mt-1 text-2xl font-semibold text-blue-400 font-mono">
            {activeIncidents}
          </div>
        </div>
        <div className="rounded border border-border bg-panel p-4">
          <div className="text-xs text-slate-400">Pending Approvals</div>
          <div
            className={`mt-1 text-2xl font-semibold font-mono ${
              pendingApprovals.length > 0 ? "text-amber-300" : "text-slate-100"
            }`}
          >
            {pendingApprovals.length}
          </div>
        </div>
      </div>

      {/* Services Table */}
      <section className="rounded border border-border bg-panel overflow-hidden">
        <div className="px-4 py-3 border-b border-border flex items-center justify-between">
          <h2 className="text-sm font-semibold text-slate-100">
            Infrastructure Services ({servicesData?.project || "opspilot-lab"})
          </h2>
          <Link href="/infrastructure" className="text-xs text-blue-400 hover:underline">
            Inspect Containers & Logs
          </Link>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-elevated text-slate-400 uppercase tracking-wider">
              <tr>
                <th className="px-4 py-2.5">Service</th>
                <th className="px-4 py-2.5">Container</th>
                <th className="px-4 py-2.5">State</th>
                <th className="px-4 py-2.5">Health</th>
                <th className="px-4 py-2.5">Runtime Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {services.length === 0 ? (
                <tr>
                  <td colSpan={5} className="px-4 py-6 text-center text-slate-500">
                    {loading ? "Loading infrastructure status..." : "No lab services observed."}
                  </td>
                </tr>
              ) : (
                services.map((svc) => (
                  <tr key={svc.service} className="hover:bg-elevated/50">
                    <td className="px-4 py-2.5 font-mono font-medium text-slate-200">
                      {svc.service}
                    </td>
                    <td className="px-4 py-2.5 font-mono text-slate-400">{svc.container_name}</td>
                    <td className="px-4 py-2.5">
                      <StatusBadge status={svc.state} />
                    </td>
                    <td className="px-4 py-2.5">
                      <StatusBadge status={svc.health} />
                    </td>
                    <td className="px-4 py-2.5 text-slate-400">{svc.status}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </section>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Recent Investigations */}
        <section className="rounded border border-border bg-panel overflow-hidden">
          <div className="px-4 py-3 border-b border-border flex items-center justify-between">
            <h2 className="text-sm font-semibold text-slate-100">Recent Investigations</h2>
            <Link href="/investigations" className="text-xs text-blue-400 hover:underline">
              New Investigation
            </Link>
          </div>
          <div className="divide-y divide-border">
            {incidents.length === 0 ? (
              <div className="p-6 text-center text-xs text-slate-500">No incidents recorded yet.</div>
            ) : (
              incidents.slice(0, 6).map((inc) => (
                <Link
                  key={inc.id}
                  href={`/investigations?id=${inc.id}`}
                  className="block px-4 py-3 hover:bg-elevated/50 transition-colors"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-medium text-slate-200 truncate">{inc.title}</span>
                    <StatusBadge status={inc.status} />
                  </div>
                  <div className="mt-1 flex items-center gap-3 text-[11px] text-slate-500 font-mono">
                    <span>{inc.target_service || "multi-service"}</span>
                    <span>•</span>
                    <span>{new Date(inc.created_at).toLocaleString()}</span>
                  </div>
                </Link>
              ))
            )}
          </div>
        </section>

        {/* Recent Tool Executions */}
        <section className="rounded border border-border bg-panel overflow-hidden">
          <div className="px-4 py-3 border-b border-border flex items-center justify-between">
            <h2 className="text-sm font-semibold text-slate-100">Recent Tool Audit Log</h2>
            <span className="text-[11px] text-slate-500 font-mono">PostgreSQL Audit</span>
          </div>
          <div className="divide-y divide-border">
            {executions.length === 0 ? (
              <div className="p-6 text-center text-xs text-slate-500">No tool calls recorded yet.</div>
            ) : (
              executions.slice(0, 6).map((ex) => (
                <div key={ex.id} className="px-4 py-2.5 flex items-center justify-between gap-2">
                  <div className="min-w-0">
                    <div className="text-xs font-mono text-slate-200 truncate">{ex.tool_name}</div>
                    <div className="text-[11px] text-slate-500 font-mono truncate">
                      {JSON.stringify(ex.arguments)}
                    </div>
                  </div>
                  <div className="flex items-center gap-2 shrink-0">
                    {ex.duration_ms != null && (
                      <span className="text-[11px] font-mono text-slate-500">
                        {ex.duration_ms}ms
                      </span>
                    )}
                    <StatusBadge status={ex.status} />
                  </div>
                </div>
              ))
            )}
          </div>
        </section>
      </div>
    </div>
  );
}
