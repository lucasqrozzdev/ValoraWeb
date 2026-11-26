import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it, vi } from "vitest";
import AppNavigation from "./AppNavigation";

describe("AppNavigation", () => {
  it("starts expanded in a new browser session despite an older local preference", () => {
    vi.stubGlobal("window", {
      localStorage: {
        getItem: () => "true",
        setItem: () => {},
      },
      sessionStorage: {
        getItem: () => null,
        setItem: () => {},
      },
    });

    try {
      const markup = renderToStaticMarkup(
        <AppNavigation
          activePage="dashboard"
          onLogout={() => {}}
          onNavigate={() => {}}
          user={{ email: "pessoa@example.com", name: "Pessoa de teste" }}
        />,
      );

      expect(markup).toContain('class="configuration-header" id="main-sidebar"');
    } finally {
      vi.unstubAllGlobals();
    }
  });

  it("keeps Financeiro as a toggle and hides its destinations while collapsed", () => {
    const markup = renderToStaticMarkup(
      <AppNavigation
        activePage="dashboard"
        onLogout={() => {}}
        onNavigate={() => {}}
        user={{ email: "pessoa@example.com", name: "Pessoa de teste" }}
      />,
    );

    expect(markup).toContain('aria-controls="finance-submenu" aria-expanded="false" aria-label="Financeiro"');
    expect(markup).not.toContain('href="/financeiro"');
    expect(markup).not.toContain('href="/financeiro/receitas"');
    expect(markup).not.toContain('href="/financeiro/despesas"');
  });

  it("always renders every destination and highlights the current section", () => {
    const markup = renderToStaticMarkup(
      <AppNavigation
        activePage="incomes"
        onLogout={() => {}}
        onNavigate={() => {}}
        user={{ email: "pessoa@example.com", name: "Pessoa de teste" }}
      />,
    );

    for (const label of [
      "Dashboard",
      "Financeiro",
      "Receitas",
      "Despesas",
      "Cartões",
      "Investimentos",
      "Dívidas",
      "Metas",
      "Configurações",
    ]) {
      expect(markup).toContain(`aria-label="${label}"`);
    }
    expect(markup).toContain('aria-current="page" aria-label="Receitas" class="finance-submenu-link active" href="/financeiro/receitas"');
    expect(markup).toContain('aria-expanded="true" aria-label="Financeiro"');
    expect(markup).toContain('aria-label="Abrir navegação"');
    expect(markup).toContain('aria-label="Recolher menu lateral"');
    expect(markup).toContain('class="sidebar-link-label">Dashboard</span>');
    expect(markup).toContain('aria-haspopup="menu"');
    expect(markup).toContain("Pessoa de teste");
    expect(markup).toContain("Usuário");
  });
});
