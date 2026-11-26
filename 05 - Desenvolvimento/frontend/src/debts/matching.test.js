import { describe, expect, it } from "vitest";
import { findMatchingDebtInstallment } from "./matching";

const debts = [
  {
    id: 8,
    name: "Empréstimo pessoal",
    creditor: "Banco Exemplo",
    installments: [
      {
        id: 22,
        installment_number: 3,
        amount_cents: 55000,
        due_date: "2026-04-10",
        status: "pending",
      },
    ],
  },
];

describe("findMatchingDebtInstallment", () => {
  it("finds the existing linked installment by debt category, amount, and due date", () => {
    expect(findMatchingDebtInstallment({
      debts,
      amountCents: 55000,
      dueDate: "2026-04-10",
      description: "Pagamento",
      categoryName: "Dívidas",
    })).toEqual({ debt: debts[0], installment: debts[0].installments[0] });
  });

  it("requires a matching debt name or creditor outside the debt category", () => {
    expect(findMatchingDebtInstallment({
      debts,
      amountCents: 55000,
      dueDate: "2026-04-10",
      description: "Empréstimo pessoal - parcela",
      categoryName: "Moradia",
    })).toEqual({ debt: debts[0], installment: debts[0].installments[0] });
    expect(findMatchingDebtInstallment({
      debts,
      amountCents: 55000,
      dueDate: "2026-04-10",
      description: "Conta de luz",
      categoryName: "Moradia",
    })).toBeNull();
  });

  it("does not match another amount or due date, including settled installments", () => {
    const paidDebts = [{
      ...debts[0],
      installments: [{ ...debts[0].installments[0], status: "paid" }],
    }];
    expect(findMatchingDebtInstallment({
      debts: paidDebts,
      amountCents: 55000,
      dueDate: "2026-04-10",
      description: "Banco Exemplo",
      categoryName: "Moradia",
    })).toEqual({ debt: paidDebts[0], installment: paidDebts[0].installments[0] });
    expect(findMatchingDebtInstallment({
      debts,
      amountCents: 55001,
      dueDate: "2026-04-10",
      description: "Banco Exemplo",
      categoryName: "Moradia",
    })).toBeNull();
    expect(findMatchingDebtInstallment({
      debts,
      amountCents: 55000,
      dueDate: "2026-04-11",
      description: "Banco Exemplo",
      categoryName: "Moradia",
    })).toBeNull();
  });
});
