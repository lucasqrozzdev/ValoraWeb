import { describe, expect, it } from "vitest";
import { formatDate } from "./formatting";

describe("configuration date formatting", () => {
  it("displays ISO dates in the configured Brazilian format", () => {
    expect(formatDate("2026-12-05")).toBe("05/12/2026");
    expect(formatDate("invalid")).toBe("invalid");
  });
});
