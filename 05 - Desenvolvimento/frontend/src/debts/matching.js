function normalize(value) {
  return String(value ?? "").trim().toLocaleLowerCase("pt-BR");
}

export function findMatchingDebtInstallment({
  debts,
  amountCents,
  dueDate,
  description,
  categoryName,
}) {
  const categoryIsDebt = normalize(categoryName) === "dívidas";
  const normalizedDescription = normalize(description);
  for (const debt of debts) {
    const descriptionMatches = categoryIsDebt
      || normalizedDescription.includes(normalize(debt.name))
      || normalizedDescription.includes(normalize(debt.creditor));
    if (!descriptionMatches) continue;

    const installment = debt.installments.find(
      (item) => item.due_date === dueDate
        && item.amount_cents === amountCents,
    );
    if (installment) return { debt, installment };
  }
  return null;
}
