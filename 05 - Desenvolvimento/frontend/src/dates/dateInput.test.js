import { describe, expect, it } from "vitest";
import {
  clampCompletedDateParts,
  formatDateForInput,
  normalizeDateInput,
} from "./dateInput";

describe("date input", () => {
  it("clamps days above 31 and months above 12", () => {
    expect(normalizeDateInput("34/13/2026")).toEqual({
      valid: true,
      display: "31/12/2026",
      iso: "2026-12-31",
    });
    expect(clampCompletedDateParts("34")).toBe("31");
    expect(clampCompletedDateParts("34/")).toBe("31/");
    expect(clampCompletedDateParts("31/13")).toBe("31/12");
  });

  it("preserves valid dates and clamps to the actual month length", () => {
    expect(normalizeDateInput("29/02/2024").iso).toBe("2024-02-29");
    expect(normalizeDateInput("31/02/2025")).toEqual({
      valid: true,
      display: "28/02/2025",
      iso: "2025-02-28",
    });
  });

  it("accepts ISO values and formats them for display", () => {
    expect(normalizeDateInput("2026-12-03").display).toBe("03/12/2026");
    expect(formatDateForInput("2026-12-03")).toBe("03/12/2026");
  });

  it("rejects incomplete or zero-valued date parts", () => {
    expect(normalizeDateInput("3/12/202").valid).toBe(false);
    expect(normalizeDateInput("00/12/2026").valid).toBe(false);
    expect(normalizeDateInput("")).toMatchObject({ valid: false, iso: "" });
  });
});
