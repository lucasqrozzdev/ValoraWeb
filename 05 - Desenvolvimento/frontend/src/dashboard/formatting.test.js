import { describe, expect, it } from "vitest";
import { formatPercentBasisPoints } from "./formatting";

describe("formatPercentBasisPoints", () => {
  it("formats signed percentages with two decimal places in pt-BR", () => {
    expect(formatPercentBasisPoints(4674)).toBe("46,74%");
    expect(formatPercentBasisPoints(-25)).toBe("-0,25%");
  });

  it("labels an undefined percentage as not applicable", () => {
    expect(formatPercentBasisPoints(null)).toBe("Não aplicável");
  });
});
