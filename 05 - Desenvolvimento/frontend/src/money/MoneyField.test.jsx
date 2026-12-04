import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import MoneyField, { converterParaCentavos, formatarCentavos } from "./MoneyField";

describe("money formatting", () => {
  it.each([
    ["100", 10000, "100,00"],
    ["1000", 100000, "1.000,00"],
    ["1234567", 123456700, "1.234.567,00"],
    ["10,5", 1050, "10,50"],
    ["10,555", 1055, "10,55"],
    ["R$ 1.234,5", 123450, "1.234,50"],
    ["abc123def", 12300, "123,00"],
  ])("converts %s and formats as %s", (source, cents, expected) => {
    expect(converterParaCentavos(source)).toBe(cents);
    expect(formatarCentavos(cents, false)).toBe(expected);
  });

  it("keeps empty and negative values invalid", () => {
    expect(converterParaCentavos("")).toBeNull();
    expect(converterParaCentavos("   ")).toBeNull();
    expect(converterParaCentavos("-10,00")).toBeNull();
  });

  it("enforces the maximum amount without rounding extra decimal places", () => {
    expect(converterParaCentavos("999.999.999,99")).toBe(99_999_999_999);
    expect(formatarCentavos(99_999_999_999, false)).toBe("999.999.999,99");
    expect(converterParaCentavos("1.000.000.000,00")).toBeNull();
  });

  it("round-trips values using integer cents", () => {
    const original = "R$ 1.234.567,89";
    expect(
      formatarCentavos(converterParaCentavos(original)),
    ).toBe(original);
  });

  it("renders a labeled decimal input with its accessible error state", () => {
    const markup = renderToStaticMarkup(
      <MoneyField
        error="Valor obrigatório."
        id="monthly-value"
        label="Valor mensal (R$)"
        onChange={() => {}}
        required
        value=""
      />,
    );
    expect(markup).toContain('inputMode="decimal"');
    expect(markup).toContain('aria-invalid="true"');
    expect(markup).toContain('for="monthly-value"');
    expect(markup).toContain("Valor obrigatório.");
  });
});
