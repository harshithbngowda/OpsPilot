import React from "react";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import ApprovalsPage from "@/app/approvals/page";
import { api } from "@/lib/api";

vi.mock("@/lib/api", async () => {
  const actual = await vi.importActual<typeof import("@/lib/api")>("@/lib/api");
  return {
    ...actual,
    api: {
      ...actual.api,
      listApprovals: vi.fn(),
      approveAction: vi.fn(),
      rejectAction: vi.fn(),
    },
  };
});

describe("ApprovalsPage", () => {
  it("renders pending approval and requires confirmation modal before submitting", async () => {
    vi.mocked(api.listApprovals).mockResolvedValue([
      {
        action_id: "act_test_1",
        incident_id: "inc-1",
        thread_id: "thr-1",
        action_type: "restart_approved_service",
        target_project: "opspilot-lab",
        target_service: "django_app",
        target_container: "opspilot-lab-django",
        action_description: "Restart django_app",
        justification: "django_app stopped",
        supporting_evidence: ["502 Bad Gateway"],
        risk_level: "low",
        expected_result: "HTTP 200",
        approval_payload_hash: "abc",
        approval_status: "PENDING",
        decision_by: null,
        decision_note: null,
        decided_at: null,
        expires_at: new Date(Date.now() + 300000).toISOString(),
        executed_at: null,
        execution_result: null,
        verification_outcome: null,
        verification_details: null,
        created_at: new Date().toISOString(),
      },
    ]);

    vi.mocked(api.approveAction).mockResolvedValue({
      approval: {
        action_id: "act_test_1",
        incident_id: "inc-1",
        thread_id: "thr-1",
        action_type: "restart_approved_service",
        target_project: "opspilot-lab",
        target_service: "django_app",
        target_container: "opspilot-lab-django",
        action_description: "Restart django_app",
        justification: "django_app stopped",
        supporting_evidence: [],
        risk_level: "low",
        expected_result: "HTTP 200",
        approval_payload_hash: "abc",
        approval_status: "EXECUTED",
        decision_by: "local-operator",
        decision_note: null,
        decided_at: new Date().toISOString(),
        expires_at: new Date().toISOString(),
        executed_at: new Date().toISOString(),
        execution_result: { ok: true },
        verification_outcome: "RECOVERED",
        verification_details: null,
        created_at: new Date().toISOString(),
      },
      investigation_status: "resolved",
      verification_outcome: "RECOVERED",
      final_report: {},
    });

    render(<ApprovalsPage />);
    expect(await screen.findByText(/act_test_1/)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Approve & Execute/i }));
    expect(screen.getByRole("dialog")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Confirm/i }));
    await waitFor(() => {
      expect(api.approveAction).toHaveBeenCalledWith("act_test_1", "");
    });
  });
});
