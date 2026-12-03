"use client";

import React, { useCallback, useEffect, useState } from "react";
import { AlertTriangle, RefreshCw, Server, Terminal } from "lucide-react";
import { StatusBadge } from "@/components/StatusBadge";
import { api, ApiError } from "@/lib/api";
import type {
  ContainerLogsResponse,
  ContainerStatusResponse,
  LabServiceItem,
  ServiceDependenciesResponse,
  ServiceHealthResponse,
} from "@/lib/types";

export default function InfrastructurePage() {
  const [services, setServices] = useState<LabServiceItem[]>([]);
  const [selected, setSelected] = useState<string>("django_app");
  const [statusDetail, setStatusDetail] = useState<ContainerStatusResponse | null>(null);
  const [healthDetail, setHealthDetail] = useState<ServiceHealthResponse | null>(null);
  const [depsDetail, setDepsDetail] = useState<ServiceDependenciesResponse | null>(null);
  const [logsDetail, setLogsDetail] = useState<ContainerLogsResponse | null>(null);
  const [tail, setTail] = useState<number>(50);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadServices = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.listServices();
      setServices(res.services);
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Failed to list lab services.");
    } finally {
      setLoading(false);
    }
  }, []);

  const inspectService = useCallback(
    async (svc: string, logTail: number) => {
      setError(null);
      try {
        const [st, hl, dp, lg] = await Promise.all([
          api.getServiceStatus(svc),
          api.getServiceHealth(svc),
          api.getServiceDependencies(svc),
          api.getServiceLogs(svc, logTail),
        ]);
        setStatusDetail(st);
        setHealthDetail(hl);
        setDepsDetail(dp);
        setLogsDetail(lg);
      } catch (err) {
        setError(err instanceof ApiError ? err.detail : `Failed to inspect ${svc}.`);
      }
    },
    [],
  );

  useEffect(() => {
    loadServices();
  }, [loadServices]);

  useEffect(() => {
    if (selected) inspectService(selected, tail);
  }, [selected, tail, inspectService]);

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <p className="text-xs text-slate-400">
          Read-only Docker inspection via MCP (`opspilot-lab`). Write actions require AI proposal +
          human approval.
        </p>
        <button
          type="button"
          onClick={() => {
            loadServices();
            if (selected) inspectService(selected, tail);
          }}
          disabled={loading}
          className="inline-flex items-center gap-1.5 rounded border border-border bg-elevated px-3 py-1.5 text-xs font-medium text-slate-200 hover:bg-slate-800 disabled:opacity-50"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
          Refresh
        </button>
      </div>

      {error && (
        <div className="rounded border border-rose-500/40 bg-rose-500/10 p-4 text-sm text-rose-300 flex items-center gap-2">
          <AlertTriangle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Service Selector Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
        {services.map((svc) => (
          <button
            key={svc.service}
            type="button"
            onClick={() => setSelected(svc.service)}
            className={`text-left rounded border p-4 transition-colors ${
              selected === svc.service
                ? "border-accent bg-accent/10"
                : "border-border bg-panel hover:bg-elevated"
            }`}
          >
            <div className="flex items-center justify-between">
              <span className="text-sm font-mono font-semibold text-slate-100 flex items-center gap-1.5">
                <Server className="h-4 w-4 text-slate-400" />
                {svc.service}
              </span>
              <StatusBadge status={svc.state} />
            </div>
            <div className="mt-2 text-xs font-mono text-slate-400">{svc.container_name}</div>
            <div className="mt-1 text-xs text-slate-400">
              Health: <StatusBadge status={svc.health} />
            </div>
          </button>
        ))}
      </div>

      {/* Selected Service Details */}
      {statusDetail && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <section className="rounded border border-border bg-panel p-4 space-y-3 text-xs">
            <h2 className="text-sm font-semibold text-slate-100">
              Container Status ({statusDetail.service})
            </h2>
            <dl className="grid grid-cols-2 gap-2 font-mono">
              <dt className="text-slate-400">Container ID</dt>
              <dd className="text-slate-200">{statusDetail.container_id || "--"}</dd>
              <dt className="text-slate-400">Image</dt>
              <dd className="text-slate-200 truncate">{statusDetail.image || "--"}</dd>
              <dt className="text-slate-400">Running</dt>
              <dd className="text-slate-200">{String(statusDetail.running)}</dd>
              <dt className="text-slate-400">Exit Code</dt>
              <dd className="text-slate-200">{statusDetail.exit_code ?? "--"}</dd>
              <dt className="text-slate-400">Restart Count</dt>
              <dd className="text-slate-200">{statusDetail.restart_count ?? 0}</dd>
              <dt className="text-slate-400">Overall Healthy</dt>
              <dd>
                <StatusBadge status={healthDetail?.overall_healthy ? "healthy" : "unhealthy"} />
              </dd>
            </dl>
            {healthDetail?.http_check && (
              <div className="rounded border border-border bg-canvas p-3 font-mono text-[11px] space-y-1">
                <div className="text-slate-400">
                  HTTP Check: {healthDetail.http_check.url} (Status:{" "}
                  {healthDetail.http_check.status_code ?? "unreachable"})
                </div>
                <div className="text-slate-300 truncate">{healthDetail.http_check.body}</div>
              </div>
            )}
          </section>

          <section className="rounded border border-border bg-panel p-4 space-y-3 text-xs">
            <h2 className="text-sm font-semibold text-slate-100">Service Dependencies</h2>
            {!depsDetail?.dependencies?.length ? (
              <p className="text-slate-500">No upstream dependencies configured.</p>
            ) : (
              <div className="space-y-2">
                {depsDetail.dependencies.map((d) => (
                  <div
                    key={d.service}
                    className="rounded border border-border bg-elevated p-3 flex items-center justify-between"
                  >
                    <span className="font-mono text-slate-200">{d.service}</span>
                    <div className="flex items-center gap-2">
                      <StatusBadge status={d.status} />
                      <StatusBadge status={d.health_status} />
                    </div>
                  </div>
                ))}
              </div>
            )}
          </section>
        </div>
      )}

      {/* Container Logs */}
      <section className="rounded border border-border bg-panel overflow-hidden">
        <div className="px-4 py-3 border-b border-border flex items-center justify-between">
          <h2 className="text-sm font-semibold text-slate-100 flex items-center gap-2">
            <Terminal className="h-4 w-4 text-slate-400" /> Container Logs ({selected})
          </h2>
          <select
            aria-label="Log tail lines"
            value={tail}
            onChange={(e) => setTail(Number(e.target.value))}
            className="rounded border border-border bg-canvas px-2 py-1 text-xs font-mono text-slate-200"
          >
            <option value={25}>Tail 25</option>
            <option value={50}>Tail 50</option>
            <option value={100}>Tail 100</option>
            <option value={200}>Tail 200</option>
          </select>
        </div>
        <pre className="p-4 bg-canvas text-[11px] font-mono text-slate-300 overflow-x-auto max-h-96 leading-relaxed">
          {logsDetail?.logs?.length
            ? logsDetail.logs.join("\n")
            : "No log lines available for this container."}
        </pre>
      </section>
    </div>
  );
}
