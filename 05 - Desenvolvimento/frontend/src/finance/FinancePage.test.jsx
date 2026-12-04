import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import FinancePage from "./FinancePage";

describe("FinancePage", () => {
  it("renders both finance destinations while the monthly summary loads", () => {
    const markup = renderToStaticMarkup(
      <FinancePage
        onLogout={() => {}}
        onNavigate={() => {}}
        user={{ name: "Pessoa de teste" }}
      />,
    );

    expect(markup).toContain('aria-label="Navegação principal"');
    expect(markup).toContain("Receitas");
    expect(markup).toContain("Despesas");
    expect(markup).toContain('role="status"');
  });
});
