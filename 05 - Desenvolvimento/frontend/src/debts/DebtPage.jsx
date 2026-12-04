import { useEffect, useState } from "react";
import { configurationApi } from "../configuration/api";
import DateField from "../dates/DateField";
import { formatIncomeDate } from "../incomes/formatting";
import MoneyField, {
  converterParaCentavos,
  formatarCentavos,
} from "../money/MoneyField";
import { debtsApi } from "./api";
import AppNavigation from "../navigation/AppNavigation";

function emptyDebt() {
  return {
    name: "",
    creditor: "",
    original_amount: "",
    installment_amount: "",
    installment_count: "1",
    opening_paid_installment_count: "0",
    due_day: "1",
  };
}

function statusLabel(status) {
  return {
    active: "Ativa",
    settled: "Quitada",
    overdue: "Atrasada",
    due_soon: "Vence em até 7 dias",
    none: "Em dia",
  }[status] ?? status;
}

export default function DebtPage({
  user,
  csrfToken,
  onLogout,
  onOpenSettings,
  onOpenExpenses,
  onOpenInvestments,
  onOpenDashboard,
  onNavigate,
  targetDebtId,
  onTargetHandled,
}) {
  const [configuration, setConfiguration] = useState(null);
  const [debts, setDebts] = useState([]);
  const [modal, setModal] = useState(null);
  const [form, setForm] = useState({});
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  async function load() {
    const [debtResult, savedConfiguration] = await Promise.all([
      debtsApi.list(),
      configurationApi.get(),
    ]);
    setDebts(debtResult.items);
    setConfiguration(savedConfiguration);
  }

  useEffect(() => {
    load().catch((loadError) => setError(loadError.message));
  }, []);

  useEffect(() => {
    if (!targetDebtId || !debts.length) return;
    document.getElementById(`debt-${targetDebtId}`)?.scrollIntoView({ behavior: "smooth" });
    onTargetHandled?.();
  }, [debts, targetDebtId, onTargetHandled]);

  function change(field, value) {
    setForm((current) => ({ ...current, [field]: value }));
  }

  function openCreate() {
    setForm(emptyDebt());
    setModal({ kind: "create" });
    setError("");
    setMessage("");
  }

  function openPay(debt, installment) {
    const account = (configuration?.accounts ?? []).find((item) => item.active);
    setForm({
      paid_date: configuration?.preferences.current_date ?? "",
      account_id: account ? String(account.id) : "",
    });
    setModal({ kind: "pay", debt, installment });
    setError("");
  }

  async function save(event) {
    event.preventDefault();
    setPending(true);
    setError("");
    setMessage("");
    try {
      if (modal.kind === "create") {
        const original = converterParaCentavos(form.original_amount);
        const installment = converterParaCentavos(form.installment_amount);
        if (original === null || original < 1 || installment === null || installment < 1) {
          setError("Informe valores positivos de até R$ 999.999.999,99.");
          return;
        }
        await debtsApi.create(
          {
            name: form.name,
            creditor: form.creditor,
            original_amount_cents: original,
            installment_amount_cents: installment,
            installment_count: Number(form.installment_count),
            opening_paid_installment_count: Number(form.opening_paid_installment_count),
            due_day: Number(form.due_day),
          },
          csrfToken,
        );
      } else {
        await debtsApi.payInstallment(
          modal.debt.id,
          modal.installment.id,
          {
            paid_date: form.paid_date,
            account_id: Number(form.account_id),
          },
          csrfToken,
        );
      }
      await load();
      setModal(null);
      setMessage(modal.kind === "create" ? "Dívida cadastrada e parcelas geradas." : "Parcela paga; despesa vinculada atualizada.");
    } catch (saveError) {
      setError(saveError.message);
    } finally {
      setPending(false);
    }
  }

  const accounts = (configuration?.accounts ?? []).filter((item) => item.active);

  return (
    <main className="configuration-page">
      <AppNavigation
        activePage="debts"
        onLogout={onLogout}
        onNavigate={onNavigate}
        user={user}
      />

      <section className="configuration-content">
        <div className="configuration-heading income-heading">
          <div>
            <h1>Dívidas</h1>
            <p>Acompanhe parcelas, vencimentos e saldo devedor.</p>
          </div>
          <button className="button button-primary" onClick={openCreate} type="button">+ Nova dívida</button>
        </div>
        {message && <p className="form-message success" role="status">{message}</p>}
        {error && !modal && <p className="form-message error" role="alert">{error}</p>}
        <p className="configuration-notice">
          Saldo devedor = parcelas restantes × valor da parcela. Cada parcela em aberto
          também aparece uma única vez em Despesas; pagar por qualquer das telas atualiza
          o mesmo lançamento e baixa a conta uma só vez.
        </p>

        {debts.map((debt) => (
          <section className="configuration-section" id={`debt-${debt.id}`} key={debt.id}>
            <div className="configuration-section-heading">
              <div>
                <h2>{debt.name}</h2>
                <p>Credor: {debt.creditor} · {debt.paid_installment_count}/{debt.installment_count} parcelas pagas</p>
              </div>
              <span className={`configuration-status ${debt.status === "settled" ? "active" : debt.alert === "overdue" ? "overdue" : "inactive"}`}>
                {statusLabel(debt.alert === "none" ? debt.status : debt.alert)}
              </span>
            </div>
            <div className="configuration-table-wrap">
              <table className="configuration-table">
                <thead><tr>
                  <th>Valor original</th>
                  <th>Valor da parcela</th>
                  <th>Parcelas pagas</th>
                  <th>Parcelas restantes</th>
                  <th>Valor amortizado</th>
                  <th>Saldo devedor</th>
                  <th>Próximo vencimento</th>
                </tr></thead>
                <tbody>
                  <tr>
                    <td>{formatarCentavos(debt.original_amount_cents)}</td>
                    <td>{formatarCentavos(debt.installment_amount_cents)}</td>
                    <td>{debt.paid_installment_count}</td>
                    <td>{debt.remaining_installment_count}</td>
                    <td>{formatarCentavos(debt.amortized_amount_cents)}</td>
                    <td>{formatarCentavos(debt.debt_balance_cents)}</td>
                    <td>{formatIncomeDate(debt.next_due_date)}</td>
                  </tr>
                </tbody>
              </table>
            </div>
            <div className="configuration-table-wrap">
              <table className="configuration-table">
                <thead><tr><th>Parcela</th><th>Vencimento</th><th>Valor</th><th>Situação</th><th>Ação</th></tr></thead>
                <tbody>
                  {debt.installments.map((installment) => (
                    <tr key={installment.id}>
                      <td>{installment.installment_number}/{debt.installment_count}</td>
                      <td>{formatIncomeDate(installment.due_date)}</td>
                      <td>{formatarCentavos(installment.amount_cents)}</td>
                      <td>
                        <span className={`configuration-status ${installment.status === "paid" ? "active" : installment.overdue ? "overdue" : "inactive"}`}>
                          {installment.status === "paid" ? "Paga" : installment.overdue ? "Atrasada" : installment.due_soon ? "Vence em até 7 dias" : "Pendente"}
                        </span>
                      </td>
                      <td>
                        {installment.status === "pending" && (
                          <button className="button button-secondary" disabled={pending || !accounts.length}
                            onClick={() => openPay(debt, installment)} type="button">
                            Pagar parcela
                          </button>
                        )}
                      </td>
                    </tr>
                  ))}
                  {!debt.installments.length && (
                    <tr><td colSpan="5">Todas as parcelas foram pagas antes do cadastro.</td></tr>
                  )}
                </tbody>
              </table>
            </div>
          </section>
        ))}
        {!debts.length && <p className="configuration-empty">Nenhuma dívida cadastrada.</p>}
      </section>

      {modal && (
        <div className="dialog-backdrop" onMouseDown={(event) => {
          if (event.target === event.currentTarget && !pending) setModal(null);
        }}>
          <section className="configuration-dialog" role="dialog" aria-modal="true"
            aria-labelledby="debt-dialog-title">
            <div className="dialog-heading">
              <div>
                <h2 id="debt-dialog-title">{modal.kind === "create" ? "Nova dívida" : "Pagar parcela"}</h2>
                {modal.debt && <p>{modal.debt.name} · parcela {modal.installment.installment_number}/{modal.debt.installment_count}</p>}
              </div>
              <button className="icon-button" type="button" aria-label="Fechar"
                disabled={pending} onClick={() => setModal(null)}>×</button>
            </div>
            {error && <p className="form-message error" role="alert">{error}</p>}
            <form className="configuration-form" onSubmit={save}>
              {modal.kind === "create" ? (
                <>
                  <div className="field">
                    <label htmlFor="debt-name">Nome da dívida</label>
                    <input id="debt-name" maxLength="160" required value={form.name}
                      onChange={(event) => change("name", event.target.value)} />
                  </div>
                  <div className="field">
                    <label htmlFor="debt-creditor">Credor</label>
                    <input id="debt-creditor" maxLength="120" required value={form.creditor}
                      onChange={(event) => change("creditor", event.target.value)} />
                  </div>
                  <MoneyField
                    id="debt-original-amount"
                    label="Valor original (R$)"
                    onChange={(value) => change("original_amount", value)}
                    required
                    value={form.original_amount}
                  />
                  <MoneyField
                    id="debt-installment-amount"
                    label="Valor da parcela (R$)"
                    onChange={(value) => change("installment_amount", value)}
                    required
                    value={form.installment_amount}
                  />
                  <div className="field">
                    <label htmlFor="debt-installment-count">Total de parcelas</label>
                    <input id="debt-installment-count" type="number" min="1" max="600" required value={form.installment_count}
                      onChange={(event) => change("installment_count", event.target.value)} />
                  </div>
                  <div className="field">
                    <label htmlFor="debt-opening-paid">Parcelas já pagas antes do cadastro</label>
                    <input id="debt-opening-paid" type="number" min="0" max={form.installment_count} required value={form.opening_paid_installment_count}
                      onChange={(event) => change("opening_paid_installment_count", event.target.value)} />
                    <small>Este histórico não gera uma nova baixa em conta.</small>
                  </div>
                  <div className="field">
                    <label htmlFor="debt-due-day">Dia de vencimento</label>
                    <input id="debt-due-day" type="number" min="1" max="31" required value={form.due_day}
                      onChange={(event) => change("due_day", event.target.value)} />
                  </div>
                </>
              ) : (
                <>
                  <div className="field">
                    <label htmlFor="debt-paid-date">Data de pagamento</label>
                    <DateField id="debt-paid-date" required value={form.paid_date}
                      onChange={(value) => change("paid_date", value)} />
                  </div>
                  <div className="field">
                    <label htmlFor="debt-payment-account">Conta de saída</label>
                    <select id="debt-payment-account" required value={form.account_id}
                      onChange={(event) => change("account_id", event.target.value)}>
                      <option value="">Selecione</option>
                      {accounts.map((account) => <option key={account.id} value={account.id}>{account.name}</option>)}
                    </select>
                  </div>
                </>
              )}
              <div className="configuration-dialog-actions">
                <button className="button button-secondary" disabled={pending} onClick={() => setModal(null)} type="button">Cancelar</button>
                <button className="button button-primary" disabled={pending || (modal.kind === "pay" && !accounts.length)} type="submit">
                  {modal.kind === "create" ? "Cadastrar dívida" : "Confirmar pagamento"}
                </button>
              </div>
            </form>
          </section>
        </div>
      )}
    </main>
  );
}
