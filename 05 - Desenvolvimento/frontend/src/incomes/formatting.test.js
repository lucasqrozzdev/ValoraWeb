import { describe, expect, it } from "vitest";
import { formatIncomeDate } from "./formatting";

describe("income formatting", () => {
  it("formats dates in Brazilian day-month-year order", () => {
    expect(formatIncomeDate("2026-12-05")).toBe("05/12/2026");
    expect(formatIncomeDate("invalid")).toBe("invalid");
  });
});
