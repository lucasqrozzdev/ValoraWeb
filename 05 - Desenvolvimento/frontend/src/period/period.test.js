import { describe, expect, it } from "vitest";
import {
  createCustomPeriod,
  createPresetPeriod,
  formatPeriodLabel,
  getCurrentMonthPeriod,
  getPeriodKey,
  parsePeriodSearch,
  serializePeriod,
  shiftMonth,
  validateCustomPeriod,
} from "./period";

describe("period selection", () => {
  it("uses the user's local month instead of the UTC month", () => {
    expect(
      getCurrentMonthPeriod(
        new Date("2026-12-01T01:00:00Z"),
        "America/Fortaleza",
      ),
    ).toMatchObject({ start: "2026-11-01", end: "2026-11-30" });
    expect(
      getCurrentMonthPeriod(
        new Date("2026-12-01T02:59:00Z"),
        "America/Fortaleza",
      ),
    ).toMatchObject({ start: "2026-11-01", end: "2026-11-30" });
    expect(
      getCurrentMonthPeriod(
        new Date("2026-12-01T03:00:00Z"),
        "America/Fortaleza",
      ),
    ).toMatchObject({ start: "2026-12-01", end: "2026-12-31" });
  });

  it("navigates months through year boundaries", () => {
    const december = getCurrentMonthPeriod(
      new Date("2026-12-15T12:00:00Z"),
      "UTC",
    );
    const january = getCurrentMonthPeriod(
      new Date("2027-01-15T12:00:00Z"),
      "UTC",
    );
    expect(createPresetPeriod("next", december).start).toBe("2027-01-01");
    expect(createPresetPeriod("previous", january).start).toBe("2026-12-01");
    expect(shiftMonth(january, -1).start).toBe("2026-12-01");
    expect(formatPeriodLabel(january)).toBe("Janeiro de 2027");
  });

  it("calculates today and Monday-to-Sunday weeks in the selected timezone", () => {
    const now = new Date("2026-12-01T01:00:00Z");
    const currentPeriod = getCurrentMonthPeriod(now, "America/Fortaleza");

    const todayPeriod = createPresetPeriod(
      "today",
      currentPeriod,
      now,
      "America/Fortaleza",
    );
    expect(todayPeriod).toMatchObject({
      start: "2026-11-30",
      end: "2026-11-30",
      type: "day",
    });
    expect(formatPeriodLabel(todayPeriod)).toBe("30/11/2026");

    const sunday = new Date("2027-01-03T12:00:00Z");
    const weekPeriod = createPresetPeriod(
      "week",
      getCurrentMonthPeriod(sunday, "UTC"),
      sunday,
      "UTC",
    );
    expect(weekPeriod).toMatchObject({
      start: "2026-12-28",
      end: "2027-01-03",
      type: "week",
    });
    expect(formatPeriodLabel(weekPeriod)).toBe("28/12/2026 - 03/01/2027");
  });

  it("returns the current month from any selected period", () => {
    const now = new Date("2026-11-26T12:00:00Z");
    const currentPeriod = getCurrentMonthPeriod(now, "UTC");
    const previousPeriod = createPresetPeriod("previous", currentPeriod);

    expect(createPresetPeriod("current", previousPeriod, now, "UTC"))
      .toMatchObject({
        start: "2026-11-01",
        end: "2026-11-30",
        preset: "current",
      });
  });

  it("serializes all-period selection without date restrictions", () => {
    const currentPeriod = getCurrentMonthPeriod(
      new Date("2026-11-26T12:00:00Z"),
      "UTC",
    );
    const allPeriod = createPresetPeriod("all", currentPeriod);
    const query = serializePeriod(allPeriod);
    const parsed = parsePeriodSearch(
      query,
      currentPeriod,
      new Date("2026-11-26T12:00:00Z"),
      "UTC",
    );

    expect(query).toBe("?periodo=todo");
    expect(parsed.error).toBe("");
    expect(parsed.period).toMatchObject({
      start: null,
      end: null,
      type: "all",
      preset: "all",
    });
    expect(formatPeriodLabel(allPeriod)).toBe("Todo o período");
  });

  it("calculates the last twelve months including leap February", () => {
    const march2024 = getCurrentMonthPeriod(
      new Date("2024-03-15T12:00:00Z"),
      "UTC",
    );
    expect(createPresetPeriod("last12", march2024)).toMatchObject({
      start: "2023-04-01",
      end: "2024-03-31",
      type: "last12",
    });
  });

  it("validates custom dates and caps the interval at five years", () => {
    expect(validateCustomPeriod("", "2026-10-15").valid).toBe(false);
    expect(validateCustomPeriod("2026-11-02", "2026-11-01").error)
      .toContain("não pode ser posterior");
    expect(validateCustomPeriod("2021-11-25", "2026-11-26").error)
      .toContain("cinco anos");
    expect(validateCustomPeriod("2021-11-25", "2026-11-25").valid).toBe(true);
    expect(createCustomPeriod("2026-10-01", "2026-11-15")).toMatchObject({
      start: "2026-10-01",
      end: "2026-11-15",
      type: "custom",
    });
  });

  it("round-trips the selected period through URL parameters", () => {
    const custom = createCustomPeriod("2026-10-01", "2026-11-15");
    const query = serializePeriod(custom);
    const parsed = parsePeriodSearch(query, getCurrentMonthPeriod());
    expect(parsed.error).toBe("");
    expect(parsed.period).toMatchObject(custom);
  });

  it("uses both boundaries to scope displayed period data", () => {
    expect(getPeriodKey(createCustomPeriod("2026-10-01", "2026-11-15")))
      .not.toBe(getPeriodKey(createCustomPeriod("2026-10-01", "2026-11-30")));
  });
});
