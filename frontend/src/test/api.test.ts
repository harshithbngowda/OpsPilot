import { describe, expect, it, vi } from "vitest";
import { api, ApiError } from "@/lib/api";

describe("OpsPilot API Client", () => {
  it("throws ApiError with backend detail on non-2xx responses", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: false,
        status: 409,
        json: async () => ({ detail: "Approval already claimed" }),
      }),
    );

    await expect(api.approveAction("act_123")).rejects.toMatchObject({
      name: "ApiError",
      status: 409,
      detail: "Approval already claimed",
    });
    vi.unstubAllGlobals();
  });

  it("parses JSON response on 200 OK", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: true,
        status: 200,
        json: async () => ({ status: "healthy", mcp_tool_count: 5 }),
      }),
    );

    const res = await api.getHealth();
    expect(res.status).toBe("healthy");
    expect(res.mcp_tool_count).toBe(5);
    vi.unstubAllGlobals();
  });
});
