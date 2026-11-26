import { describe, expect, it } from "vitest";
import {
  activeNavigationPage,
  PAGE_PATHS,
  pageForSession,
  pageFromPath,
  pathForPage,
} from "./routes";

describe("application routes", () => {
  it("resolves current and legacy finance paths", () => {
    expect(pageFromPath("/")).toBe("login");
    expect(pageFromPath("/financeiro")).toBe("dashboard");
    expect(pageFromPath("/financeiro/receitas")).toBe("incomes");
    expect(pageFromPath("/financeiro/despesas")).toBe("expenses");
    expect(pageFromPath("/receitas")).toBe("incomes");
    expect(pageFromPath("/despesas")).toBe("expenses");
    expect(PAGE_PATHS).not.toHaveProperty("finance");
  });

  it("redirects protected destinations to login without an authenticated session", () => {
    expect(pageForSession("dashboard", false)).toBe("login");
    expect(pageForSession("expenses", false)).toBe("login");
    expect(pageForSession("dashboard", true)).toBe("dashboard");
  });

  it("keeps each transaction page distinct in the navigation", () => {
    expect(activeNavigationPage("incomes")).toBe("incomes");
    expect(activeNavigationPage("expenses")).toBe("expenses");
    expect(activeNavigationPage("dashboard")).toBe("dashboard");
  });

  it("uses a stable URL for each page", () => {
    expect(pathForPage("finance")).toBe("/dashboard");
    expect(pathForPage("incomes")).toBe("/financeiro/receitas");
    expect(pathForPage("expenses")).toBe("/financeiro/despesas");
  });
});
