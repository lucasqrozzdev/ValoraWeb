import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { InvoicePaymentHistory } from "./CardPage";

describe("InvoicePaymentHistory", () => {
  it("shows a clear fallback when the API omits payment history", () => {
    const markup = renderToStaticMarkup(<InvoicePaymentHistory />);

    expect(markup).toContain('role="alert"');
    expect(markup).toContain("Histórico indisponível.");
  });
});
