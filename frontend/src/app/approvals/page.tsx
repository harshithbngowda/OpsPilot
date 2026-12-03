"use client";

import React, { useCallback, useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2, RefreshCw, ShieldAlert, ShieldCheck, XCircle } from "lucide-react";
import { StatusBadge } from "@/components/StatusBadge";
import { api, ApiError } from "@/lib/api";
import type { RemediationProposalResponse } from "@/lib/types";

export default function ApprovalsPage() {
  const [approvals, setApprovals] = useState<RemediationProposalResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [confirmTarget, setConfirmTarget] = useState<{
    item: RemediationProposalResponse;
    decision: "approve" | "reject";
  } | null>(null);
  const [note, setNote] = useState("");
  const [submittingId, setSubmittingId] = useState<string | null>(null);
  const [lastOutcome, setLastOutcome] = useState<string | null>(null);

  const loadApprovals = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.listApprovals();
      setApprovals(data);
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Failed to load approval requests.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadApprovals();
  }, [loadApprovals]);

  const handleConfirm = async () => {
    if (!confirmTarget || submittingId) return;
    const { item, decision } = confirmTarget;
    setSubmittingId(item.action_id);
    setError(null);
    setLastOutcome(null);
    try {
      const res =
        decision === "approve"
          ? await api.approveAction(item.action_id, note)
          : await api.rejectAction(item.action_id, note);
      setLastOutcome(
        `Action ${item.action_id}: status=${res.approval.approval_status}${
          res.verification_outcome ? `, verification=${res.verification_outcome}` : ""
        }`,
      );
      setConfirmTarget(null);
      setNote("");
      await loadApprovals();
    } catch (err) {
      setError(err instanceof ApiError ? `HTTP ${err.status}: ${err.detail}` : "Approval request failed.");
      setConfirmTarget(null);
      await loadApprovals();
    } finally {
      setSubmittingId(null);
    }
  };

  const pending = approvals.filter((a) => a.approval_status === "PENDING");
  const history = approvals.filter((a) => a.approval_status !== "PENDING");

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <p className="text-xs text-slate-400">
          Human-in-the-loop gate for allow-listed remediation. Backend enforces expiry, payload hash,
          and single-use locking.
        </p>
        <button
          type="button"
          onClick={loadApprovals}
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

      {lastOutcome && (
        <div className="rounded border border-blue-500/40 bg-blue-500/10 p-4 text-sm text-blue-200 flex items-center gap-2">
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          <span className="font-mono text-xs">{lastOutcome}</span>
        </div>
      )}

      {/* Pending Proposals */}
      <section className="space-y-3">
        <h2 className="text-sm font-semibold text-slate-100 flex items-center gap-2">
          <ShieldAlert className="h-4 w-4 text-amber-400" /> Pending Approvals ({pending.length})
        </h2>

        {pending.length === 0 ? (
          <div className="rounded border border-border bg-panel p-6 text-center text-xs text-slate-500">
            No pending remediation proposals.
          </div>
        ) : (
          pending.map((item) => (
            <div
              key={item.action_id}
              className="rounded border border-amber-500/30 bg-panel p-4 lg:p-5 space-y-4"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="space-y-0.5">
                  <div className="text-sm font-semibold text-slate-100">
                    {item.action_type} → <span className="font-mono text-amber-300">{item.target_service}</span>
                  </div>
                  <div className="text-xs font-mono text-slate-400">
                    Action: {item.action_id} • Container: {item.target_container} • Expires:{" "}
                    {new Date(item.expires_at).toLocaleString()}
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <span className="rounded border border-border bg-elevated px-2 py-0.5 text-xs font-mono text-slate-300">
                    Risk: {item.risk_level}
                  </span>
                  <StatusBadge status={item.approval_status} />
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
                <div className="rounded border border-border bg-canvas p-3 space-y-1">
                  <div className="font-medium text-slate-400">Justification</div>
                  <p className="text-slate-200">{item.justification}</p>
                </div>
                <div className="rounded border border-border bg-canvas p-3 space-y-1">
                  <div className="font-medium text-slate-400">Expected Result</div>
                  <p className="text-slate-200">{item.expected_result}</p>
                </div>
              </div>

              {item.supporting_evidence.length > 0 && (
                <div className="text-xs">
                  <div className="text-slate-400 mb-1">Supporting Evidence</div>
                  <ul className="list-disc pl-4 text-slate-300 space-y-0.5 font-mono">
                    {item.supporting_evidence.map((ev, i) => (
                      <li key={i}>{ev}</li>
                    ))}
                  </ul>
                </div>
              )}

              <div className="flex items-center justify-end gap-3 pt-2 border-t border-border">
                <button
                  type="button"
                  disabled={submittingId === item.action_id}
                  onClick={() => setConfirmTarget({ item, decision: "reject" })}
                  className="inline-flex items-center gap-1.5 rounded border border-rose-500/40 bg-rose-500/10 px-3 py-1.5 text-xs font-medium text-rose-300 hover:bg-rose-500/20 disabled:opacity-50"
                >
                  <XCircle className="h-3.5 w-3.5" /> Reject
                </button>
                <button
                  type="button"
                  disabled={submittingId === item.action_id}
                  onClick={() => setConfirmTarget({ item, decision: "approve" })}
                  className="inline-flex items-center gap-1.5 rounded border border-emerald-500/40 bg-emerald-500/15 px-3 py-1.5 text-xs font-medium text-emerald-300 hover:bg-emerald-500/25 disabled:opacity-50"
                >
                  <ShieldCheck className="h-3.5 w-3.5" /> Approve & Execute
                </button>
              </div>
            </div>
          ))
        )}
      </section>

      {/* Approval Audit History */}
      <section className="rounded border border-border bg-panel overflow-hidden">
        <div className="px-4 py-3 border-b border-border">
          <h2 className="text-sm font-semibold text-slate-100">
            Approval & Verification History ({history.length})
          </h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-elevated text-slate-400 uppercase tracking-wider">
              <tr>
                <th className="px-4 py-2.5">Action ID</th>
                <th className="px-4 py-2.5">Target</th>
                <th className="px-4 py-2.5">Approval Status</th>
                <th className="px-4 py-2.5">Verification</th>
                <th className="px-4 py-2.5">Created</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {history.length === 0 ? (
                <tr>
                  <td colSpan={5} className="px-4 py-6 text-center text-slate-500">
                    No past approval decisions recorded.
                  </td>
                </tr>
              ) : (
                history.map((h) => (
                  <tr key={h.action_id} className="hover:bg-elevated/50">
                    <td className="px-4 py-2.5 font-mono text-slate-300">{h.action_id}</td>
                    <td className="px-4 py-2.5 font-mono text-slate-200">{h.target_service}</td>
                    <td className="px-4 py-2.5">
                      <StatusBadge status={h.approval_status} />
                    </td>
                    <td className="px-4 py-2.5">
                      {h.verification_outcome ? (
                        <StatusBadge status={h.verification_outcome} />
                      ) : (
                        <span className="text-slate-500">--</span>
                      )}
                    </td>
                    <td className="px-4 py-2.5 text-slate-400 font-mono">
                      {new Date(h.created_at).toLocaleString()}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </section>

      {/* Confirmation Dialog */}
      {confirmTarget && (
        <div
          role="dialog"
          aria-modal="true"
          className="fixed inset-0 z-50 bg-black/70 flex items-center justify-center p-4"
        >
          <div className="w-full max-w-md rounded border border-border bg-panel p-5 space-y-4">
            <h3 className="text-sm font-semibold text-slate-100">
              {confirmTarget.decision === "approve"
                ? "Confirm Remediation Execution"
                : "Confirm Remediation Rejection"}
            </h3>
            <p className="text-xs text-slate-300">
              Action: <span className="font-mono text-white">{confirmTarget.item.action_type}</span>
              <br />
              Target Service:{" "}
              <span className="font-mono text-white">{confirmTarget.item.target_service}</span> (
              <span className="font-mono">{confirmTarget.item.target_container}</span>)
            </p>
            <div>
              <label className="block text-xs text-slate-400 mb-1">Operator Note (optional)</label>
              <input
                type="text"
                value={note}
                onChange={(e) => setNote(e.target.value)}
                placeholder="Reason or verification note"
                className="w-full rounded border border-border bg-canvas px-3 py-1.5 text-xs text-slate-100 focus:outline-none focus:border-accent"
              />
            </div>
            <div className="flex justify-end gap-2">
              <button
                type="button"
                disabled={submittingId !== null}
                onClick={() => setConfirmTarget(null)}
                className="rounded border border-border bg-elevated px-3 py-1.5 text-xs text-slate-300 hover:bg-slate-800"
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={submittingId !== null}
                onClick={handleConfirm}
                className={`rounded px-3 py-1.5 text-xs font-medium text-white disabled:opacity-50 ${
                  confirmTarget.decision === "approve"
                    ? "bg-emerald-600 hover:bg-emerald-500"
                    : "bg-rose-600 hover:bg-rose-500"
                }`}
              >
                {submittingId ? "Submitting..." : "Confirm"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
