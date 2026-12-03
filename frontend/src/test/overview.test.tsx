import React from "react";
import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import OverviewPage from "@/app/page";
import { api } from "@/lib/api";

vi.mock("@/lib/api", async () => {
  const actual = await vi.importActual<typeof import("@/lib/api")>("@/lib/api");
  return {
    ...actual,
    api: {
      ...actual.api,
      listServices: vi.fn(),
      listIncidents: vi.fn(),
      listPendingApprovals: vi.fn(),
      listToolExecutions: vi.fn(),
    },
  };
});

describe("OverviewPage", () => {
  it("displays unavailable banner when backend API calls fail", async () => {
    vi.mocked(api.listServices).mockRejectedValue(new Error("offline"));
    vi.mocked(api.listIncidents).mockRejectedValue(new Error("offline"));
    vi.mocked(api.listPendingApprovals).mockRejectedValue(new Error("offline"));
    vi.mocked(api.listToolExecutions).mockRejectedValue(new Error("offline"));

    render(<OverviewPage />);
    expect(
      await screen.findByText(/Unable to reach OpsPilot backend/i),
    ).toBeInTheDocument();
  });
});
