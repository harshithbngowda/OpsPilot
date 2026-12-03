"use client";

import React, { Suspense, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import {
  AlertTriangle,
  Bot,
  CheckCircle2,
  Clock,
  FileText,
  Play,
  ShieldAlert,
  Wrench,
} from "lucide-react";
import { StatusBadge } from "@/components/StatusBadge";
import { api, ApiError } from "@/lib/api";
import type { IncidentDetailResponse, InvestigationStateResponse } from "@/lib/types";

const EXAMPLE_QUERIES = [
  "My Django application is returning 502. Investigate and fix it.",
  "Check whether my Django application is healthy.",
  "Explain the steps in the Django database troubleshooting runbook.",
];

const AGENT_STAGES = [
  { key: "supervisor", label: "Supervisor", role: "Plan & Route" },
  { key: "observability", label: "Observability", role: "MCP Docker & Health" },
  { key: "knowledge", label: "Knowledge", role: "RAG Runbooks" },
  { key: "rca", label: "Root Cause", role: "Evidence Correlation" },
  { key: "remediation", label: "Remediation", role: "Propose & Gate" },
];

function InvestigationWorkspace() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const activeId = searchParams.get("id");

  const [question, setQuestion] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [incident, setIncident] = useState<IncidentDetailResponse | null>(null);
  const [graphState, setGraphState] = useState<InvestigationStateResponse | null>(null);

  const fetchProgress = useCallback(async (id: string) => {
    try {
      const [inc, st] = await Promise.all([
        api.getIncident(id),
        api.getInvestigationState(id),
      ]);
      setIncident(inc);
      setGraphState(st);
      setError(null);
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.detail);
      } else {
        setError("Failed to fetch investigation progress.");
      }
    }
  }, []);

  useEffect(() => {
    if (!activeId) return;
    fetchProgress(activeId);
  }, [activeId, fetchProgress]);

  useEffect(() => {
    if (!activeId) return;
    const status = graphState?.investigation_status || incident?.status;
    if (!status || ["queued", "investigating", "analyzing"].includes(status)) {
      const timer = setInterval(() => {
        fetchProgress(activeId);
      }, 3000);
      return () => clearInterval(timer);
    }
  }, [activeId, graphState?.investigation_status, incident?.status, fetchProgress]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!question.trim() || submitting) return;
    setSubmitting(true);
    setError(null);
    try {
      const started = await api.startInvestigation(question.trim());
      router.push(`/investigations?id=${started.incident_id}`);
      await fetchProgress(started.incident_id);
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Failed to start investigation.");
    } finally {
      setSubmitting(false);
    }
  };

  const timeline = graphState?.timeline || [];
  const overallStatus = graphState?.investigation_status || incident?.status || null;
  const report = graphState?.final_report as Record<string, unknown> | null;

  const getStageStatus = (key: string): string => {
    const events = timeline.filter((t) => t.agent === key);
    if (events.length > 0) return events[events.length - 1].status;
    if (
      overallStatus &&
      ["queued", "investigating"].includes(overallStatus) &&
      graphState?.selected_agents?.includes(key)
    ) {
      return "pending";
    }
    return "idle";
  };

  return (
    <div className="space-y-6">
      {/* Input Panel */}
      <section className="rounded border border-border bg-panel p-4 lg:p-5 space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-sm font-semibold text-slate-100">Start AI Investigation</h2>
            <p className="text-xs text-slate-400">
              LangGraph coordinates Supervisor, Observability (MCP), Knowledge (RAG), RCA, and
              Remediation. CPU inference typically takes 1–3 minutes; state persists in PostgreSQL.
            </p>
          </div>
          {overallStatus && <StatusBadge status={overallStatus} />}
        </div>

        <form onSubmit={handleSubmit} className="flex flex-col sm:flex-row gap-3">
          <input
            type="text"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="Describe the incident (e.g., My application is returning 502 Bad Gateway...)"
            aria-label="Incident description"
            className="flex-1 rounded border border-border bg-canvas px-3 py-2 text-sm text-slate-100 placeholder:text-slate-500 focus:outline-none focus:border-accent"
          />
          <button
            type="submit"
            disabled={submitting || !question.trim()}
            className="inline-flex items-center justify-center gap-2 rounded bg-accent px-4 py-2 text-sm font-medium text-white hover:bg-blue-600 disabled:opacity-50"
          >
            <Play className="h-4 w-4" />
            {submitting ? "Starting..." : "Investigate"}
          </button>
        </form>

        <div className="flex flex-wrap gap-2">
          {EXAMPLE_QUERIES.map((q) => (
            <button
              key={q}
              type="button"
              onClick={() => setQuestion(q)}
              className="rounded border border-border bg-elevated px-2.5 py-1 text-xs text-slate-300 hover:border-slate-600 hover:text-white"
            >
              {q}
            </button>
          ))}
        </div>
      </section>

      {error && (
        <div className="rounded border border-rose-500/40 bg-rose-500/10 p-4 text-sm text-rose-300 flex items-center gap-2">
          <AlertTriangle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {activeId && (
        <>
          {/* Approval Checkpoint Alert */}
          {(overallStatus === "awaiting_approval" || incident?.status === "awaiting_approval") &&
            graphState?.pending_action_id && (
              <div className="rounded border border-amber-500/40 bg-amber-500/10 p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div className="flex items-start gap-3">
                  <ShieldAlert className="h-5 w-5 text-amber-400 shrink-0 mt-0.5" />
                  <div>
                    <div className="text-sm font-semibold text-amber-200">
                      Human Approval Required (LangGraph Paused)
                    </div>
                    <div className="text-xs text-amber-300/80 font-mono mt-0.5">
                      Action ID: {graphState.pending_action_id}
                    </div>
                  </div>
                </div>
                <Link
                  href="/approvals"
                  className="inline-flex items-center justify-center rounded bg-amber-500/20 border border-amber-500/40 px-3 py-1.5 text-xs font-medium text-amber-200 hover:bg-amber-500/30"
                >
                  Open Approval Center
                </Link>
              </div>
            )}

          {/* Specialist Agent Pipeline */}
          <section className="rounded border border-border bg-panel p-4 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
              <span className="font-semibold text-slate-200 flex items-center gap-1.5">
                <Bot className="h-4 w-4 text-accent" /> Multi-Agent Execution Stages
              </span>
              <div className="font-mono text-slate-400">
                Incident: {activeId} {graphState?.thread_id ? `• Thread: ${graphState.thread_id}` : ""}
              </div>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-5 gap-2.5">
              {AGENT_STAGES.map((stage) => {
                const st = getStageStatus(stage.key);
                return (
                  <div
                    key={stage.key}
                    className={`rounded border p-3 ${
                      st === "completed" || st === "awaiting_approval"
                        ? "border-emerald-500/30 bg-emerald-500/5"
                        : st === "failed"
                          ? "border-rose-500/30 bg-rose-500/5"
                          : st === "pending"
                            ? "border-blue-500/30 bg-blue-500/5"
                            : "border-border bg-elevated/40"
                    }`}
                  >
                    <div className="text-xs font-semibold text-slate-200">{stage.label}</div>
                    <div className="text-[11px] text-slate-400 mb-2">{stage.role}</div>
                    <StatusBadge status={st} />
                  </div>
                );
              })}
            </div>
          </section>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Timeline */}
            <section className="rounded border border-border bg-panel p-4 space-y-3">
              <h3 className="text-sm font-semibold text-slate-100 flex items-center gap-1.5">
                <Clock className="h-4 w-4 text-slate-400" /> Investigation Timeline
              </h3>
              {timeline.length === 0 ? (
                <p className="text-xs text-slate-500">
                  Waiting for first agent checkpoint in PostgreSQL...
                </p>
              ) : (
                <div className="space-y-2.5">
                  {timeline.map((ev, idx) => (
                    <div
                      key={`${ev.agent}-${idx}`}
                      className="rounded border border-border bg-elevated/50 p-3 text-xs"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-mono font-semibold text-slate-200">{ev.agent}</span>
                        <StatusBadge status={ev.status} />
                      </div>
                      <p className="mt-1 text-slate-300">{ev.detail}</p>
                      <div className="mt-1 text-[10px] font-mono text-slate-500">
                        {new Date(ev.timestamp).toLocaleTimeString()}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </section>

            {/* RCA & Citations */}
            <section className="rounded border border-border bg-panel p-4 space-y-4">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-semibold text-slate-100 flex items-center gap-1.5">
                  <CheckCircle2 className="h-4 w-4 text-slate-400" /> Root Cause & Evidence
                </h3>
                {graphState?.confidence_level && (
                  <span className="text-xs font-mono text-slate-300">
                    Confidence: <strong>{graphState.confidence_level}</strong>
                  </span>
                )}
              </div>

              <div>
                <div className="text-xs font-medium text-slate-400 mb-1">
                  Probable Root Causes (Hypotheses)
                </div>
                {graphState?.root_cause_hypotheses?.length ? (
                  <ul className="list-disc pl-4 space-y-1 text-xs text-slate-200">
                    {graphState.root_cause_hypotheses.map((h, i) => (
                      <li key={i}>{h}</li>
                    ))}
                  </ul>
                ) : (
                  <p className="text-xs text-slate-500">Pending RCA completion.</p>
                )}
              </div>

              <div>
                <div className="text-xs font-medium text-slate-400 mb-1 flex items-center gap-1">
                  <FileText className="h-3.5 w-3.5" /> Retrieved RAG Citations
                </div>
                {graphState?.retrieved_document_citations?.length ? (
                  <ul className="space-y-1 text-xs font-mono text-blue-300">
                    {graphState.retrieved_document_citations.map((c, i) => (
                      <li key={i} className="rounded bg-elevated px-2 py-1 border border-border">
                        {c}
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="text-xs text-slate-500">No citations retrieved.</p>
                )}
              </div>
            </section>
          </div>

          {/* Tool Executions */}
          <section className="rounded border border-border bg-panel overflow-hidden">
            <div className="px-4 py-3 border-b border-border flex items-center gap-2">
              <Wrench className="h-4 w-4 text-slate-400" />
              <h3 className="text-sm font-semibold text-slate-100">
                Executed Tools & Observations ({incident?.tool_executions?.length || 0})
              </h3>
            </div>
            <div className="divide-y divide-border">
              {!incident?.tool_executions?.length ? (
                <div className="p-4 text-xs text-slate-500">No tool executions recorded yet.</div>
              ) : (
                incident.tool_executions.map((tx) => (
                  <div key={tx.id} className="p-4 space-y-2 text-xs">
                    <div className="flex items-center justify-between">
                      <span className="font-mono font-semibold text-slate-200">
                        {tx.tool_name}({JSON.stringify(tx.arguments)})
                      </span>
                      <div className="flex items-center gap-2">
                        {tx.duration_ms != null && (
                          <span className="font-mono text-slate-500">{tx.duration_ms}ms</span>
                        )}
                        <StatusBadge status={tx.status} />
                      </div>
                    </div>
                    {tx.result && (
                      <pre className="rounded bg-canvas border border-border p-2.5 text-[11px] font-mono text-slate-300 overflow-x-auto max-h-44">
                        {JSON.stringify(tx.result, null, 2)}
                      </pre>
                    )}
                  </div>
                ))
              )}
            </div>
          </section>

          {/* Final Report */}
          {report && (
            <section className="rounded border border-border bg-panel p-4 space-y-2">
              <h3 className="text-sm font-semibold text-slate-100">Final Incident Report</h3>
              <pre className="rounded bg-canvas border border-border p-3 text-xs font-mono text-slate-300 overflow-x-auto max-h-96">
                {JSON.stringify(report, null, 2)}
              </pre>
            </section>
          )}
        </>
      )}
    </div>
  );
}

export default function InvestigationsPage() {
  return (
    <Suspense fallback={<div className="text-xs text-slate-400">Loading investigation view...</div>}>
      <InvestigationWorkspace />
    </Suspense>
  );
}
