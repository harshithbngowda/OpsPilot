"use client";

import React, { useEffect, useState } from "react";
import { AlertTriangle, Cpu, Database, Wrench } from "lucide-react";
import { StatusBadge } from "@/components/StatusBadge";
import { api, ApiError, getApiBaseUrl } from "@/lib/api";
import type { BackendHealthResponse, LLMStatusResponse, MCPToolInfo } from "@/lib/types";

export default function SettingsPage() {
  const [health, setHealth] = useState<BackendHealthResponse | null>(null);
  const [llm, setLlm] = useState<LLMStatusResponse | null>(null);
  const [tools, setTools] = useState<MCPToolInfo[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([api.getHealth(), api.getLLMStatus(), api.listAvailableTools()])
      .then(([h, l, t]) => {
        setHealth(h);
        setLlm(l);
        setTools(t);
      })
      .catch((err) =>
        setError(err instanceof ApiError ? err.detail : "Failed to query system configuration."),
      );
  }, []);

  return (
    <div className="space-y-6">
      {error && (
        <div className="rounded border border-rose-500/40 bg-rose-500/10 p-4 text-sm text-rose-300 flex items-center gap-2">
          <AlertTriangle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <section className="rounded border border-border bg-panel p-4 space-y-3 text-xs">
          <h2 className="text-sm font-semibold text-slate-100 flex items-center gap-2">
            <Database className="h-4 w-4 text-accent" /> Control Plane & Database
          </h2>
          <dl className="grid grid-cols-2 gap-2.5 font-mono">
            <dt className="text-slate-400">Backend API URL</dt>
            <dd className="text-slate-200">{getApiBaseUrl()}</dd>
            <dt className="text-slate-400">Environment</dt>
            <dd className="text-slate-200">{health?.environment || "--"}</dd>
            <dt className="text-slate-400">PostgreSQL</dt>
            <dd>
              <StatusBadge status={health?.database_connected ? "healthy" : "unhealthy"} />
            </dd>
            <dt className="text-slate-400">pgvector Extension</dt>
            <dd>
              <StatusBadge status={health?.pgvector_enabled ? "healthy" : "unhealthy"} />
            </dd>
            <dt className="text-slate-400">MCP Server</dt>
            <dd>
              <StatusBadge status={health?.mcp_server_reachable ? "healthy" : "unhealthy"} />
            </dd>
          </dl>
        </section>

        <section className="rounded border border-border bg-panel p-4 space-y-3 text-xs">
          <h2 className="text-sm font-semibold text-slate-100 flex items-center gap-2">
            <Cpu className="h-4 w-4 text-accent" /> Local AI Runtime (Ollama)
          </h2>
          <dl className="grid grid-cols-2 gap-2.5 font-mono">
            <dt className="text-slate-400">Ollama URL</dt>
            <dd className="text-slate-200">{llm?.base_url || "--"}</dd>
            <dt className="text-slate-400">Reachable</dt>
            <dd>
              <StatusBadge status={llm?.ollama_reachable ? "healthy" : "unhealthy"} />
            </dd>
            <dt className="text-slate-400">Chat Model</dt>
            <dd className="text-slate-200">{llm?.configured_model || "--"}</dd>
            <dt className="text-slate-400">Model Installed</dt>
            <dd>
              <StatusBadge status={llm?.model_available ? "healthy" : "unhealthy"} />
            </dd>
            <dt className="text-slate-400">Available Models</dt>
            <dd className="text-slate-300">
              {llm?.available_models?.length ? llm.available_models.join(", ") : "--"}
            </dd>
          </dl>
        </section>
      </div>

      <section className="rounded border border-border bg-panel overflow-hidden">
        <div className="px-4 py-3 border-b border-border flex items-center gap-2">
          <Wrench className="h-4 w-4 text-slate-400" />
          <h2 className="text-sm font-semibold text-slate-100">
            Discovered Read-Only MCP Tools ({tools.length})
          </h2>
        </div>
        <div className="divide-y divide-border text-xs">
          {tools.map((t) => (
            <div key={t.name} className="px-4 py-3">
              <div className="font-mono font-semibold text-slate-200">{t.name}</div>
              <div className="text-slate-400 mt-0.5">{t.description}</div>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
