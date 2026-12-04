import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import ExpensePage from "./ExpensePage";

describe("ExpensePage", () => {
  it("does not show an empty state while the selected period is loading", () => {
    const markup = renderToStaticMarkup(
      <ExpensePage
        user={{ name: "Pessoa de teste" }}
        csrfToken=""
        onLogout={() => {}}
        onOpenCards={() => {}}
        onOpenSettings={() => {}}
        onOpenIncomes={() => {}}
      />,
    );

    expect(markup).toContain("Vencidas");
    expect(markup).toContain("Carregando despesas do período");
    expect(markup).not.toContain("Nenhuma despesa encontrada");
    expect(markup).toContain("R$ 0,00");
  });
});
