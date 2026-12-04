import { afterEach, describe, expect, it, vi } from "vitest";

import {
  clearPendingRequests,
  fetchWithIdempotency,
} from "./idempotency.js";

afterEach(() => {
  clearPendingRequests();
  vi.unstubAllGlobals();
});

describe("fetchWithIdempotency", () => {
  it("reuses a key after a network failure and clears it after a response", async () => {
    const fetchMock = vi
      .fn()
      .mockRejectedValueOnce(new TypeError("network unavailable"))
      .mockResolvedValueOnce(new Response("{}", { status: 201 }))
      .mockResolvedValueOnce(new Response("{}", { status: 201 }));
    vi.stubGlobal("fetch", fetchMock);
    const options = { method: "POST", body: "{}" };

    await expect(
      fetchWithIdempotency("/api/expenses", options),
    ).rejects.toThrow("network unavailable");
    await fetchWithIdempotency("/api/expenses", options);
    await fetchWithIdempotency("/api/expenses", options);

    const firstKey = fetchMock.mock.calls[0][1].headers.get("Idempotency-Key");
    const retryKey = fetchMock.mock.calls[1][1].headers.get("Idempotency-Key");
    const nextSubmissionKey = fetchMock.mock.calls[2][1].headers.get(
      "Idempotency-Key",
    );
    expect(retryKey).toBe(firstKey);
    expect(nextSubmissionKey).not.toBe(firstKey);
  });

  it("discards pending idempotency keys when changing accounts", async () => {
    const fetchMock = vi
      .fn()
      .mockRejectedValueOnce(new TypeError("network unavailable"))
      .mockResolvedValueOnce(new Response("{}", { status: 201 }))
      .mockResolvedValueOnce(new Response("{}", { status: 201 }));
    vi.stubGlobal("fetch", fetchMock);
    const options = { method: "POST", body: '{"amount_cents":100}' };

    await expect(fetchWithIdempotency("/api/expenses", options)).rejects.toThrow();
    await fetchWithIdempotency("/api/expenses", options);
    const previousKey = fetchMock.mock.calls[1][1].headers.get("Idempotency-Key");

    clearPendingRequests();
    await fetchWithIdempotency("/api/expenses", options);
    const newKey = fetchMock.mock.calls[2][1].headers.get("Idempotency-Key");

    expect(newKey).not.toBe(previousKey);
  });
});
