import { describe, expect, it } from "vitest";
import { formatPercentageTenths } from "./formatting";

describe("card formatting", () => {
  it("formats utilization without floating-point arithmetic", () => {
    expect(formatPercentageTenths(592)).toBe("59,2%");
  });
});
