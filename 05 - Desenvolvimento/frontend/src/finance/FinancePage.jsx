import { useEffect, useState } from "react";
import { dashboardApi } from "../dashboard/api";
import { formatarCentavos } from "../money/MoneyField";
import AppNavigation from "../navigation/AppNavigation";

function currentMonthRange() {
  const today = new Date();
  const month = `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, "0")}`;
  const finalDay = new Date(today.getFullYear(), today.getMonth() + 1, 0).getDate();
  return {
    from: `${month}-01`,
    to: `${month}-${String(finalDay).padStart(2, "0")}`,
  };
}

function FinanceCard({ kind, title, summary, onClick }) {
  return (
    <button
      className={`finance-card finance-card-${kind}`}
      onClick={onClick}
      type="button"
    >
      <span className="finance-card-icon" aria-hidden="true">
        {kind === "income" ? (
          <svg viewBox="0 0 24 24" fill="none">
            <path d="M4 17.5 9 12l3.5 3.5L20 7" />
            <path d="M14.5 7H20v5.5" />
          </svg>
        ) : (
          <svg viewBox="0 0 24 24" fill="none">
            <path d="M4 7h16M6.5 7l1 12h9l1-12M9.5 7V5h5v2" />
            <path d="M10 10v6m4-6v6" />
          </svg>
        )}
      </span>
      <span className="finance-card-copy">
        <strong>{title}</strong>
        <span>{summary}</span>
      </span>
      <span className="finance-card-arrow" aria-hidden="true">→</span>
    </button>
  );
}

export default function FinancePage({ user, onLogout, onNavigate }) {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    const range = currentMonthRange();
    dashboardApi.get(range)
      .then((result) => {
        if (active) setData(result);
      })
      .catch((loadError) => {
        if (active) setError(loadError.message);
      });
    return () => { active = false; };
  }, []);

  const summary = data?.summary;
  const incomeSummary = summary
    ? `Recebido neste mês: ${formatarCentavos(summary.received_income_cents)}`
    : error ? "Resumo mensal indisponível." : "Carregando resumo do mês...";
  const expenseSummary = summary
    ? `Pago neste mês: ${formatarCentavos(summary.paid_expense_cents)}`
    : error ? "Resumo mensal indisponível." : "Carregando resumo do mês...";

  return (
    <main className="configuration-page finance-page">
      <AppNavigation
        activePage="finance"
        onLogout={onLogout}
        onNavigate={onNavigate}
        user={user}
      />
      <section className="configuration-content">
        <div className="configuration-heading">
          <h1>Financeiro</h1>
          <p>Acompanhe suas receitas e despesas do mês atual.</p>
        </div>
        {error && <p className="form-message error" role="alert">{error}</p>}
        {!summary && !error && (
          <p className="finance-loading" role="status">Carregando resumo mensal...</p>
        )}
        <div className="finance-card-grid">
          <FinanceCard
            kind="income"
            onClick={() => onNavigate("incomes")}
            summary={incomeSummary}
            title="Receitas"
          />
          <FinanceCard
            kind="expense"
            onClick={() => onNavigate("expenses")}
            summary={expenseSummary}
            title="Despesas"
          />
        </div>
      </section>
    </main>
  );
}
