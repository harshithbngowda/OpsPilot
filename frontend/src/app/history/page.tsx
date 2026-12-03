"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { AlertTriangle, ExternalLink, Search } from "lucide-react";
import { StatusBadge } from "@/components/StatusBadge";
import { api, ApiError } from "@/lib/api";
import type { IncidentDetailResponse, IncidentResponse } from "@/lib/types";

export default function HistoryPage() {
  const [incidents, setIncidents] = useState<IncidentResponse[]>([]);
  const [filterText, setFilterText] = useState("");
  const [statusFilter, setStatusFilter] = useState("ALL");
  const [selected, setSelected] = useState<IncidentDetailResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .listIncidents(100)
      .then(setIncidents)
      .catch((err) =>
        setError(err instanceof ApiError ? err.detail : "Failed to load incident history."),
      );
  }, []);

  const filtered = incidents.filter((inc) => {
    const matchesText =
      !filterText.trim() ||
      inc.title.toLowerCase().includes(filterText.toLowerCase()) ||
      inc.id.toLowerCase().includes(filterText.toLowerCase());
    const matchesStatus = statusFilter === "ALL" || inc.status === statusFilter;
    return matchesText && matchesStatus;
  });

  const handleSelect = async (id: string) => {
    setError(null);
    try {
      setSelected(await api.getIncident(id));
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Failed to load incident details.");
    }
  };

  return (
    <div className="space-y-6">
      {error && (
        <div className="rounded border border-rose-500/40 bg-rose-500/10 p-4 text-sm text-rose-300 flex items-center gap-2">
          <AlertTriangle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      <div className="flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="h-4 w-4 text-slate-500 absolute left-3 top-2.5" />
          <input
            type="text"
            value={filterText}
            onChange={(e) => setFilterText(e.target.value)}
            placeholder="Search incidents by title or ID..."
            className="w-full rounded border border-border bg-panel pl-9 pr-3 py-2 text-xs text-slate-100 placeholder:text-slate-500"
          />
        </div>
        <select
          aria-label="Filter by status"
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="rounded border border-border bg-panel px-3 py-2 text-xs text-slate-200"
        >
          <option value="ALL">All Statuses</option>
          <option value="resolved">resolved</option>
          <option value="awaiting_approval">awaiting_approval</option>
          <option value="investigated">investigated</option>
          <option value="rejected">rejected</option>
          <option value="verification_failed">verification_failed</option>
          <option value="failed">failed</option>
        </select>
      </div>

      <section className="rounded border border-border bg-panel overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-elevated text-slate-400 uppercase tracking-wider">
              <tr>
                <th className="px-4 py-2.5">Title</th>
                <th className="px-4 py-2.5">Service</th>
                <th className="px-4 py-2.5">Status</th>
                <th className="px-4 py-2.5">Created</th>
                <th className="px-4 py-2.5 text-right">View</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {filtered.length === 0 ? (
                <tr>
                  <td colSpan={5} className="px-4 py-6 text-center text-slate-500">
                    No matching incidents.
                  </td>
                </tr>
              ) : (
                filtered.map((inc) => (
                  <tr key={inc.id} className="hover:bg-elevated/50">
                    <td className="px-4 py-2.5 text-slate-200 font-medium max-w-md truncate">
                      <button
                        type="button"
                        onClick={() => handleSelect(inc.id)}
                        className="text-left hover:text-blue-400"
                      >
                        {inc.title}
                      </button>
                    </td>
                    <td className="px-4 py-2.5 font-mono text-slate-400">
                      {inc.target_service || "--"}
                    </td>
                    <td className="px-4 py-2.5">
                      <StatusBadge status={inc.status} />
                    </td>
                    <td className="px-4 py-2.5 font-mono text-slate-400">
                      {new Date(inc.created_at).toLocaleString()}
                    </td>
                    <td className="px-4 py-2.5 text-right">
                      <Link
                        href={`/investigations?id=${inc.id}`}
                        className="inline-flex items-center gap-1 text-blue-400 hover:underline"
                      >
                        Open <ExternalLink className="h-3 w-3" />
                      </Link>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </section>

      {selected && (
        <section className="rounded border border-border bg-panel p-4 space-y-3 text-xs">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-slate-100">{selected.title}</h2>
            <StatusBadge status={selected.status} />
          </div>
          <div className="font-mono text-slate-400">
            ID: {selected.id} • Thread: {selected.thread_id || "--"}
          </div>
          <pre className="rounded bg-canvas border border-border p-3 font-mono text-[11px] text-slate-300 overflow-x-auto max-h-80">
            {JSON.stringify(
              {
                hypotheses: selected.hypotheses,
                proposed_action: selected.proposed_action,
                executed_action: selected.executed_action,
                verified_outcome: selected.verified_outcome,
                tool_executions_count: selected.tool_executions.length,
              },
              null,
              2,
            )}
          </pre>
        </section>
      )}
    </div>
  );
}
