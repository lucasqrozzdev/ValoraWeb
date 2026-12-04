import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import DashboardPage from "./DashboardPage";

describe("DashboardPage", () => {
  it("renders the month selector, custom range, and accessible loading state", () => {
    const noop = () => {};
    const markup = renderToStaticMarkup(
      <DashboardPage
        user={{ name: "Pessoa de teste" }}
        onLogout={noop}
        onOpenCards={noop}
        onOpenDebts={noop}
        onOpenExpenses={noop}
        onOpenIncomes={noop}
        onOpenInvestments={noop}
        onOpenGoals={noop}
        onOpenSettings={noop}
      />,
    );

    expect(markup).toContain("Controle financeiro, com clareza.");
    expect(markup).toContain("Acompanhe suas receitas, despesas e saldos em cada período.");
    expect(markup).toContain("Selecionar mês do dashboard");
    expect(markup).toContain("Mês anterior");
    expect(markup).toContain("Próximo mês");
    expect(markup).toContain("Intervalo personalizado");
    expect(markup).toContain('role="status"');
    expect(markup).not.toContain(">Atualizar</button>");
    expect(markup).not.toContain("Atualizar dados");
  });

  it("renders user-provided text as text rather than markup", () => {
    const markup = renderToStaticMarkup(
      <DashboardPage
        user={{ name: '<img src=x onerror="alert(1)">' }}
        onLogout={() => {}}
        onOpenCards={() => {}}
        onOpenDebts={() => {}}
        onOpenExpenses={() => {}}
        onOpenIncomes={() => {}}
        onOpenInvestments={() => {}}
        onOpenGoals={() => {}}
        onOpenSettings={() => {}}
      />,
    );

    expect(markup).toContain("&lt;img");
    expect(markup).not.toContain('<img src="x"');
  });
});
