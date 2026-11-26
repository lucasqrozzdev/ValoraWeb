import { useEffect, useRef, useState } from "react";
import { configurationApi } from "../configuration/api";
import { formatDate } from "../configuration/formatting";
import { debtsApi } from "../debts/api";
import { findMatchingDebtInstallment } from "../debts/matching";
import MoneyField, {
  converterParaCentavos,
  formatarCentavos,
} from "../money/MoneyField";
import { expensesApi } from "./api";
import AppNavigation from "../navigation/AppNavigation";
import AdvancedSearchPanel from "../finance/AdvancedSearchPanel";
import FinancialSummary from "../finance/FinancialSummary";
import PeriodSelector from "../period/PeriodSelector";
import { getPeriodKey } from "../period/period";
import usePeriod from "../period/usePeriod";

const EMPTY_FILTERS = {
  category_id: "",
  subcategory_id: "",
  expense_type: "",
  payment_method_id: "",
  status: "",
  account_id: "",
  origin: "",
  description: "",
  advanced_from: "",
  advanced_to: "",
  min_amount: "",
  max_amount: "",
};
const FREQUENCIES = [
  ["weekly", "Semanal"],
  ["monthly", "Mensal"],
  ["yearly", "Anual"],
];

const EMPTY_RESULT = {
  items: [],
  total_amount_cents: 0,
  total_paid_cents: 0,
  total_pending_cents: 0,
  total_expected_cents: 0,
};

function expenseRequestFilters(filters) {
  const { min_amount, max_amount, ...otherFilters } = filters;
  const minAmountCents = min_amount ? converterParaCentavos(min_amount) : "";
  const maxAmountCents = max_amount ? converterParaCentavos(max_amount) : "";
  if ((min_amount && minAmountCents === null) || (max_amount && maxAmountCents === null)) {
    throw new Error("Informe valores mínimos e máximos válidos.");
  }
  return {
    ...otherFilters,
    min_amount_cents: minAmountCents,
    max_amount_cents: maxAmountCents,
  };
}

function sumAmounts(items) {
  return items.reduce((total, item) => total + item.amount_cents, 0);
}

function emptyForm(configuration) {
  const categories = (configuration?.categories ?? []).filter(
    (category) => category.nature === "expense" && category.active,
  );
  const methods = (configuration?.payment_methods ?? []).filter(
    (method) => method.active && !method.is_credit_card,
  );
  const accounts = (configuration?.accounts ?? []).filter((account) => account.active);
  return {
    description: "",
    amount: "",
    transaction_date: configuration?.preferences.current_date ?? "",
    due_date: configuration?.preferences.current_date ?? "",
    paid_date: configuration?.preferences.current_date ?? "",
    category_id: categories[0] ? String(categories[0].id) : "",
    subcategory_id: "",
    expense_type: "variable",
    payment_method_id: methods[0] ? String(methods[0].id) : "",
    account_id: accounts[0] ? String(accounts[0].id) : "",
    status: "pending",
    recurrence_frequency: "",
    recurrence_end_date: "",
    notes: "",
    apply_to_future: false,
  };
}

function expenseForm(expense) {
  return {
    description: expense.description,
    amount: formatarCentavos(expense.amount_cents, false),
    transaction_date: expense.transaction_date,
    due_date: expense.due_date,
    paid_date: expense.paid_date ?? "",
    category_id: String(expense.category_id),
    subcategory_id: expense.subcategory_id ? String(expense.subcategory_id) : "",
    expense_type: expense.expense_type,
    payment_method_id: String(expense.payment_method_id),
    account_id: String(expense.account_id),
    status: expense.status,
    recurrence_frequency: expense.recurrence_frequency ?? "",
    recurrence_end_date: expense.recurrence_end_date ?? "",
    notes: expense.notes ?? "",
    apply_to_future: false,
  };
}

function statusLabel(status) {
  return { pending: "Pendente", overdue: "Atrasada", paid: "Paga" }[status] ?? status;
}

export default function ExpensePage({
  user,
  csrfToken,
  onLogout,
  onOpenCards,
  onOpenSettings,
  onOpenIncomes,
  onOpenDebts,
  onOpenDashboard,
  onNavigate,
}) {
  const [configuration, setConfiguration] = useState(null);
  const [debts, setDebts] = useState([]);
  const [result, setResult] = useState({ ...EMPTY_RESULT, periodKey: null });
  const loadRequest = useRef(0);
  const [filters, setFilters] = useState(EMPTY_FILTERS);
  const [appliedFilters, setAppliedFilters] = useState(EMPTY_FILTERS);
  const [modal, setModal] = useState(null);
  const [form, setForm] = useState({});
  const [throughDate, setThroughDate] = useState("");
  const [searchOpen, setSearchOpen] = useState(false);
  const [pending, setPending] = useState(false);
  const [listLoading, setListLoading] = useState(true);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [debtMatch, setDebtMatch] = useState(null);
  const periodState = usePeriod(configuration?.preferences.timezone);
  const { currentPeriod, period, timeZone } = periodState;
  const visibleResult = result.periodKey === getPeriodKey(period) ? result : EMPTY_RESULT;

  async function load(nextFilters = appliedFilters, nextPeriod = period) {
    const requestId = ++loadRequest.current;
    const [expenseResult, savedConfiguration, debtResult] = await Promise.all([
      expensesApi.list({
        ...expenseRequestFilters(nextFilters),
        inicio: nextPeriod.start,
        fim: nextPeriod.end,
      }),
      configurationApi.get(),
      debtsApi.list(),
    ]);
    if (requestId !== loadRequest.current) return;
    setResult({ ...expenseResult, periodKey: getPeriodKey(nextPeriod) });
    setConfiguration(savedConfiguration);
    setDebts(debtResult.items);
  }

  useEffect(() => {
    let active = true;
    setListLoading(true);
    load(appliedFilters, period)
      .catch((loadError) => {
        if (active) setError(loadError.message);
      })
      .finally(() => {
        if (active) setListLoading(false);
      });
    return () => {
      active = false;
    };
  }, [period.start, period.end]);

  useEffect(() => {
    if (periodState.error) setError(periodState.error);
  }, [periodState.error]);

  function change(field, value) {
    if (debtMatch) setError("");
    setDebtMatch(null);
    setForm((current) => ({ ...current, [field]: value }));
  }

  function openCreate() {
    setForm(emptyForm(configuration));
    setModal({ kind: "create" });
    setDebtMatch(null);
    setError("");
    setMessage("");
  }

  function openEdit(expense) {
    setForm(expenseForm(expense));
    setModal({ kind: "edit", expense });
    setError("");
    setMessage("");
  }

  function openPay(expense) {
    setForm({
      paid_date: configuration?.preferences.current_date ?? "",
      account_id: String(
        expense.account_id ?? accounts.find((account) => account.active)?.id ?? "",
      ),
    });
    setModal({ kind: "pay", expense });
    setError("");
    setMessage("");
  }

  async function save(event) {
    event.preventDefault();
    const amountCents = converterParaCentavos(form.amount);
    if (amountCents === null || amountCents < 1) {
      setError("Informe um valor positivo de até R$ 999.999.999,99.");
      return;
    }
    if (modal.kind === "create" && form.status === "paid" && !form.paid_date) {
      setError("Informe a data de pagamento.");
      return;
    }
    if (modal.kind === "create") {
      const selectedCategory = configuration?.categories?.find(
        (category) => String(category.id) === String(form.category_id),
      );
      const matchingDebt = findMatchingDebtInstallment({
        debts,
        amountCents,
        dueDate: form.due_date,
        description: form.description,
        categoryName: selectedCategory?.name,
      });
      if (matchingDebt) {
        setDebtMatch(matchingDebt);
        setError(
          "Esta despesa corresponde a uma parcela que já foi gerada para uma dívida.",
        );
        return;
      }
      setDebtMatch(null);
    }
    setPending(true);
    setError("");
    setMessage("");
    try {
      const payload = {
        description: form.description,
        amount_cents: amountCents,
        transaction_date: form.transaction_date,
        due_date: form.due_date,
        category_id: Number(form.category_id),
        subcategory_id: form.subcategory_id ? Number(form.subcategory_id) : null,
        expense_type: form.expense_type,
        payment_method_id: Number(form.payment_method_id),
        account_id: Number(form.account_id),
        notes: form.notes.trim() || null,
      };
      if (modal.kind === "create") {
        payload.status = form.status;
        payload.paid_date = form.status === "paid" ? form.paid_date : null;
        if (form.recurrence_frequency) {
          payload.recurrence_frequency = form.recurrence_frequency;
          payload.recurrence_end_date = form.recurrence_end_date || null;
        }
        await expensesApi.create(payload, csrfToken);
      } else {
        if (modal.expense.recurrence_frequency) {
          payload.recurrence_frequency = form.recurrence_frequency;
          payload.recurrence_end_date = form.recurrence_end_date || null;
          payload.apply_to_future = form.apply_to_future;
        }
        await expensesApi.update(modal.expense.id, payload, csrfToken);
      }
      await load();
      setModal(null);
      setMessage(modal.kind === "create" ? "Despesa cadastrada." : "Despesa atualizada.");
    } catch (saveError) {
      setError(saveError.message);
    } finally {
      setPending(false);
    }
  }

  async function confirmPayment(event) {
    event.preventDefault();
    setPending(true);
    setError("");
    try {
      await expensesApi.pay(
        modal.expense.id,
        { paid_date: form.paid_date, account_id: Number(form.account_id) },
        csrfToken,
      );
      await load();
      setModal(null);
      setMessage("Pagamento confirmado; o saldo foi atualizado.");
    } catch (paymentError) {
      setError(paymentError.message);
    } finally {
      setPending(false);
    }
  }

  async function remove(expense) {
    if (!window.confirm(`Excluir a despesa “${expense.description}”?`)) return;
    setPending(true);
    setError("");
    setMessage("");
    try {
      await expensesApi.remove(expense.id, csrfToken);
      await load();
      setMessage("Despesa excluída.");
    } catch (deleteError) {
      setError(deleteError.message);
    } finally {
      setPending(false);
    }
  }

  async function applyFilters(event) {
    event.preventDefault();
    setPending(true);
    setError("");
    try {
      setAppliedFilters({ ...filters });
      await load(filters, period);
    } catch (filterError) {
      setError(filterError.message);
    } finally {
      setPending(false);
    }
  }

  async function clearFilters() {
    setFilters({ ...EMPTY_FILTERS });
    setAppliedFilters({ ...EMPTY_FILTERS });
    setPending(true);
    setError("");
    try {
      await load(EMPTY_FILTERS, period);
    } catch (filterError) {
      setError(filterError.message);
    } finally {
      setPending(false);
    }
  }

  async function generateOccurrences() {
    if (!throughDate) {
      setError("Informe até qual data deseja gerar as ocorrências.");
      return;
    }
    setPending(true);
    setError("");
    setMessage("");
    try {
      const generated = await expensesApi.generateRecurrences(throughDate, csrfToken);
      await load();
      setMessage(
        generated.generated_count
          ? `${generated.generated_count} ocorrência(s) criada(s).`
          : "Nenhuma nova ocorrência para gerar.",
      );
    } catch (generationError) {
      setError(generationError.message);
    } finally {
      setPending(false);
    }
  }

  const categories = (configuration?.categories ?? []).filter(
    (category) => category.nature === "expense" && category.active,
  );
  const selectedCategory = categories.find(
    (category) => String(category.id) === String(form.category_id),
  );
  const subcategories = selectedCategory?.subcategories ?? [];
  const methods = (configuration?.payment_methods ?? []).filter(
    (method) => method.active && !method.is_credit_card,
  );
  const accounts = (configuration?.accounts ?? []).filter((account) => account.active);
  const overdueExpenses = visibleResult.items.filter((expense) => expense.status === "overdue");
  const pendingExpenses = visibleResult.items.filter((expense) => expense.status === "pending");

  return (
    <main className="configuration-page">
      <AppNavigation
        activePage="expenses"
        onLogout={onLogout}
        onNavigate={onNavigate}
        user={user}
      />

      <section className="configuration-content">
        <nav className="breadcrumbs" aria-label="Navegação atual">
          <span>Financeiro</span>
          <span aria-hidden="true">›</span>
          <span aria-current="page">Despesas</span>
        </nav>
        <div className="configuration-heading income-heading">
          <div>
            <h1>Despesas</h1>
            <p>Registre, acompanhe vencimentos e confirme pagamentos.</p>
          </div>
        </div>
        <div className="finance-toolbar">
          <div className="finance-toolbar-actions">
            <button
              className="button button-primary"
              disabled={!configuration || !accounts.length || !categories.length || !methods.length}
              onClick={openCreate}
              type="button"
            >
              + Adicionar
            </button>
          </div>
          <div className="finance-toolbar-controls">
            <PeriodSelector
              currentPeriod={currentPeriod}
              loading={pending || listLoading}
              onSelect={(nextPeriod) => {
                setError("");
                setMessage("");
                periodState.selectPeriod(nextPeriod);
              }}
              period={period}
              timeZone={timeZone}
            />
            <button
              aria-controls="expense-advanced-search"
              aria-expanded={searchOpen}
              aria-label={searchOpen ? "Ocultar pesquisa avançada" : "Mostrar pesquisa avançada"}
              className={`finance-search-toggle${searchOpen ? " is-active" : ""}`}
              onClick={() => setSearchOpen((open) => !open)}
              type="button"
            >
              <svg aria-hidden="true" fill="none" viewBox="0 0 24 24">
                <circle cx="10.8" cy="10.8" r="6.3" />
                <path d="m15.5 15.5 4 4" />
              </svg>
            </button>
          </div>
        </div>
        <AdvancedSearchPanel
          id="expense-advanced-search"
          onClear={clearFilters}
          onSubmit={applyFilters}
          open={searchOpen}
          pending={pending}
        >
          <div className="field">
            <label htmlFor="expense-filter-category">Categoria</label>
            <select id="expense-filter-category" value={filters.category_id}
              onChange={(event) => setFilters({
                ...filters, category_id: event.target.value, subcategory_id: "",
              })}>
              <option value="">Todas</option>
              {categories.map((category) => (
                <option key={category.id} value={category.id}>{category.name}</option>
              ))}
            </select>
          </div>
          <div className="field">
            <label htmlFor="expense-filter-subcategory">Subcategoria</label>
            <select id="expense-filter-subcategory" value={filters.subcategory_id}
              onChange={(event) => setFilters({
                ...filters, subcategory_id: event.target.value,
              })}>
              <option value="">Todas</option>
              {categories.flatMap((category) => category.subcategories ?? []).map((item) => (
                <option key={item.id} value={item.id}>{item.name}</option>
              ))}
            </select>
          </div>
          <div className="field">
            <label htmlFor="expense-filter-description">Descrição</label>
            <input id="expense-filter-description" maxLength="200" value={filters.description}
              onChange={(event) => setFilters({ ...filters, description: event.target.value })} />
          </div>
          <div className="field">
            <label htmlFor="expense-filter-account">Conta</label>
            <select id="expense-filter-account" value={filters.account_id}
              onChange={(event) => setFilters({ ...filters, account_id: event.target.value })}>
              <option value="">Todas</option>
              {accounts.map((account) => (
                <option key={account.id} value={account.id}>{account.name}</option>
              ))}
            </select>
          </div>
          <div className="field">
            <label htmlFor="expense-filter-type">Tipo</label>
            <select id="expense-filter-type" value={filters.expense_type}
              onChange={(event) => setFilters({
                ...filters, expense_type: event.target.value,
              })}>
              <option value="">Todos</option>
              <option value="fixed">Fixa</option>
              <option value="variable">Variável</option>
            </select>
          </div>
          <div className="field">
            <label htmlFor="expense-filter-origin">Origem</label>
            <select id="expense-filter-origin" value={filters.origin}
              onChange={(event) => setFilters({ ...filters, origin: event.target.value })}>
              <option value="">Todas</option>
              <option value="manual">Manual</option>
              <option value="card">Cartão</option>
              <option value="debt">Dívida</option>
            </select>
          </div>
          <div className="field">
            <label htmlFor="expense-filter-method">Forma de pagamento</label>
            <select id="expense-filter-method" value={filters.payment_method_id}
              onChange={(event) => setFilters({
                ...filters, payment_method_id: event.target.value,
              })}>
              <option value="">Todas</option>
              {(configuration?.payment_methods ?? []).map((method) => (
                <option key={method.id} value={method.id}>{method.name}</option>
              ))}
            </select>
          </div>
          <div className="field">
            <label htmlFor="expense-filter-status">Situação</label>
            <select id="expense-filter-status" value={filters.status}
              onChange={(event) => setFilters({ ...filters, status: event.target.value })}>
              <option value="">Todas</option>
              <option value="pending">Pendente</option>
              <option value="overdue">Atrasada</option>
              <option value="paid">Paga</option>
            </select>
          </div>
          <div className="field">
            <label htmlFor="expense-filter-date-from">Período inicial</label>
            <input id="expense-filter-date-from" type="date" value={filters.advanced_from}
              onChange={(event) => setFilters({ ...filters, advanced_from: event.target.value })} />
          </div>
          <div className="field">
            <label htmlFor="expense-filter-date-to">Período final</label>
            <input id="expense-filter-date-to" type="date" value={filters.advanced_to}
              onChange={(event) => setFilters({ ...filters, advanced_to: event.target.value })} />
          </div>
          <MoneyField
            id="expense-filter-min-amount"
            label="Valor mínimo (R$)"
            onChange={(value) => setFilters({ ...filters, min_amount: value })}
            value={filters.min_amount}
          />
          <MoneyField
            id="expense-filter-max-amount"
            label="Valor máximo (R$)"
            onChange={(value) => setFilters({ ...filters, max_amount: value })}
            value={filters.max_amount}
          />
        </AdvancedSearchPanel>

        {(!accounts.length || !categories.length || !methods.length) && (
          <p className="configuration-notice" role="status">
            Cadastre uma conta, categoria de despesa e forma de pagamento sem cartão
            antes de registrar despesas.
          </p>
        )}
        {message && <p className="form-message success" role="status">{message}</p>}
        {error && <p className="form-message error" role="alert">{error}</p>}
        <FinancialSummary
          items={[
            {
              title: "Total de despesas",
              value: formatarCentavos(visibleResult.total_amount_cents),
              detail: `${visibleResult.items.length} lançamento(s) no período`,
              icon: "total",
              tone: "primary",
            },
            {
              title: "Pagas",
              value: formatarCentavos(visibleResult.total_paid_cents ?? 0),
              detail: "pagamentos confirmados",
              icon: "received",
              tone: "success",
            },
            {
              title: "Pendentes",
              value: formatarCentavos(sumAmounts(pendingExpenses)),
              detail: `${pendingExpenses.length} ainda no prazo`,
              icon: "pending",
              tone: "warning",
            },
            {
              title: "Vencidas",
              value: formatarCentavos(sumAmounts(overdueExpenses)),
              detail: `${overdueExpenses.length} aguardando pagamento`,
              icon: "overdue",
              tone: "danger",
            },
          ]}
          label="Indicadores de despesas do período"
        />

        <div className="configuration-section-heading">
          <div>
            <h2>Despesas cadastradas</h2>
            <p>{visibleResult.items.length} lançamento(s) correspondentes aos filtros.</p>
          </div>
        </div>
        {listLoading && (
          <p className="period-list-loading" role="status">Carregando despesas do período…</p>
        )}
        <div className="configuration-table-wrap">
          <table className="configuration-table">
            <thead>
              <tr>
                <th>Descrição</th>
                <th>Valor</th>
                <th>Lançamento</th>
                <th>Vencimento</th>
                <th>Categoria</th>
                <th>Tipo</th>
                <th>Pagamento</th>
                <th>Origem</th>
                <th>Situação</th>
                <th>Ações</th>
              </tr>
            </thead>
            <tbody>
              {visibleResult.items.map((expense) => (
                <tr key={expense.id}>
                  <td>
                    {expense.origin === "card" && expense.source_description ? (
                      <button
                        className="expense-source-notice"
                        disabled={!expense.card_id || !expense.purchase_id}
                        onClick={() => onOpenCards({
                          cardId: expense.card_id,
                          purchaseId: expense.purchase_id,
                        })}
                        type="button"
                      >
                        {expense.source_description} · {expense.installment_number}/
                        {expense.installment_count}
                      </button>
                    ) : expense.description}
                  </td>
                  <td>
                    {formatarCentavos(expense.amount_cents)}
                  </td>
                  <td>{formatDate(expense.transaction_date)}</td>
                  <td>{formatDate(expense.due_date)}</td>
                  <td>
                    {expense.category_name}
                    {expense.subcategory_name && <small>{expense.subcategory_name}</small>}
                  </td>
                  <td>{expense.expense_type === "fixed" ? "Fixa" : "Variável"}</td>
                  <td>{expense.payment_method_name}</td>
                  <td>
                    {expense.origin === "card"
                      ? `Cartão${expense.card_name ? ` · ${expense.card_name}` : ""}`
                      : expense.origin === "debt"
                        ? `Dívida${expense.debt_name ? ` · ${expense.debt_name}` : ""}`
                        : "Manual"}
                    {expense.installment_number && (
                      <small>Parcela {expense.installment_number}</small>
                    )}
                  </td>
                  <td>
                    <span className={`configuration-status ${expense.status === "paid"
                      ? "active" : expense.status === "overdue" ? "overdue" : "inactive"}`}>
                      {statusLabel(expense.status)}
                    </span>
                  </td>
                  <td>
                    <div className="configuration-actions">
                      {expense.status !== "paid" && expense.origin !== "card" && (
                        <button className="button button-secondary" type="button"
                          disabled={pending} onClick={() => openPay(expense)}>
                          Pagar
                        </button>
                      )}
                      {expense.origin === "manual" && (
                        <>
                          <button className="button button-secondary" type="button"
                            disabled={pending} onClick={() => openEdit(expense)}>
                            Editar
                          </button>
                          <button className="button button-secondary" type="button"
                            disabled={pending} onClick={() => remove(expense)}>
                            Excluir
                          </button>
                        </>
                      )}
                      {expense.origin === "card" && (
                        <span className="expense-source-notice">
                          Pagar pela fatura
                        </span>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
              {!listLoading && !visibleResult.items.length && (
                <tr><td className="configuration-empty" colSpan="10">
                  Nenhuma despesa encontrada para os filtros selecionados.
                </td></tr>
              )}
            </tbody>
          </table>
        </div>

        <section className="income-recurrence-tools" aria-labelledby="expense-recurrence-title">
          <div>
            <h2 id="expense-recurrence-title">Despesas recorrentes</h2>
            <p>Gere ocorrências pendentes até a data informada; a geração repetida não duplica vencimentos.</p>
          </div>
          <div className="income-generate-control">
            <div className="field">
              <label htmlFor="expense-through-date">Gerar até</label>
              <input id="expense-through-date" type="date" value={throughDate}
                onChange={(event) => setThroughDate(event.target.value)} />
            </div>
            <button className="button button-secondary" disabled={pending}
              onClick={generateOccurrences} type="button">Gerar ocorrências</button>
          </div>
        </section>
      </section>

      {modal && (
        <div className="dialog-backdrop" onMouseDown={(event) => {
          if (event.target === event.currentTarget && !pending) setModal(null);
        }}>
          {modal.kind === "pay" ? (
            <section className="configuration-dialog" role="dialog" aria-modal="true"
              aria-labelledby="expense-dialog-title">
              <div className="dialog-heading">
                <div>
                  <h2 id="expense-dialog-title">Confirmar pagamento</h2>
                  <p>
                    {modal.expense.description} · {formatarCentavos(modal.expense.amount_cents)}
                  </p>
                </div>
                <button className="icon-button" type="button" aria-label="Fechar"
                  disabled={pending} onClick={() => setModal(null)}>×</button>
              </div>
              {error && <p className="form-message error" role="alert">{error}</p>}
              <form className="configuration-form" onSubmit={confirmPayment}>
                <div className="field">
                  <label htmlFor="expense-paid-date">Data de pagamento</label>
                  <input id="expense-paid-date" type="date" required value={form.paid_date}
                    onChange={(event) => change("paid_date", event.target.value)} />
                </div>
                <div className="field">
                  <label htmlFor="expense-paid-account">Conta de saída</label>
                  <select id="expense-paid-account" required value={form.account_id}
                    onChange={(event) => change("account_id", event.target.value)}>
                    {accounts.map((account) => (
                      <option key={account.id} value={account.id}>{account.name}</option>
                    ))}
                  </select>
                </div>
                <div className="configuration-dialog-actions">
                  <button className="button button-secondary" type="button"
                    disabled={pending} onClick={() => setModal(null)}>Cancelar</button>
                  <button className="button button-primary" disabled={pending} type="submit">
                    Confirmar pagamento
                  </button>
                </div>
              </form>
            </section>
          ) : (
            <section className="configuration-dialog income-dialog" role="dialog" aria-modal="true"
              aria-labelledby="expense-dialog-title">
              <div className="dialog-heading">
                <div>
                  <h2 id="expense-dialog-title">
                    {modal.kind === "create" ? "Nova despesa" : "Editar despesa"}
                  </h2>
                  <p>Valores informados em reais; o sistema persiste centavos inteiros.</p>
                </div>
                <button className="icon-button" type="button" aria-label="Fechar"
                  disabled={pending} onClick={() => setModal(null)}>×</button>
              </div>
              {error && <p className="form-message error" role="alert">{error}</p>}
              {debtMatch && (
                <div className="configuration-notice" role="status">
                  <p>
                    A parcela {debtMatch.installment.installment_number}/
                    {debtMatch.debt.installment_count} de “{debtMatch.debt.name}” já
                    aparece nas despesas como lançamento vinculado.
                  </p>
                  <button className="button button-secondary" type="button"
                    onClick={() => {
                      setModal(null);
                      onOpenDebts?.(debtMatch.debt.id);
                    }}>
                    Abrir dívida vinculada
                  </button>
                </div>
              )}
              <form className="configuration-form" onSubmit={save}>
                <div className="field">
                  <label htmlFor="expense-description">Descrição</label>
                  <input id="expense-description" required maxLength="200"
                    value={form.description}
                    onChange={(event) => change("description", event.target.value)} />
                </div>
                <MoneyField
                  id="expense-amount"
                  label="Valor (R$)"
                  onChange={(value) => change("amount", value)}
                  required
                  value={form.amount}
                />
                <div className="field">
                  <label htmlFor="expense-transaction-date">Data do lançamento</label>
                  <input id="expense-transaction-date" type="date" required
                    value={form.transaction_date}
                    onChange={(event) => change("transaction_date", event.target.value)} />
                </div>
                <div className="field">
                  <label htmlFor="expense-due-date">Vencimento</label>
                  <input id="expense-due-date" type="date" required value={form.due_date}
                    onChange={(event) => change("due_date", event.target.value)} />
                </div>
                {modal.kind === "create" && (
                  <div className="field">
                    <label htmlFor="expense-status">Situação</label>
                    <select id="expense-status" value={form.status}
                      onChange={(event) => change("status", event.target.value)}>
                      <option value="pending">Pendente</option>
                      <option value="paid">Paga</option>
                    </select>
                  </div>
                )}
                {modal.kind === "create" && form.status === "paid" && (
                  <div className="field">
                    <label htmlFor="expense-initial-paid-date">Data de pagamento</label>
                    <input id="expense-initial-paid-date" type="date" required
                      value={form.paid_date}
                      onChange={(event) => change("paid_date", event.target.value)} />
                  </div>
                )}
                <div className="field">
                  <label htmlFor="expense-category">Categoria</label>
                  <select id="expense-category" required value={form.category_id}
                    onChange={(event) => {
                      change("category_id", event.target.value);
                      change("subcategory_id", "");
                    }}>
                    <option value="">Selecione</option>
                    {categories.map((category) => (
                      <option key={category.id} value={category.id}>{category.name}</option>
                    ))}
                  </select>
                </div>
                <div className="field">
                  <label htmlFor="expense-subcategory">Subcategoria (opcional)</label>
                  <select id="expense-subcategory" value={form.subcategory_id}
                    onChange={(event) => change("subcategory_id", event.target.value)}>
                    <option value="">Sem subcategoria</option>
                    {subcategories.map((subcategory) => (
                      <option key={subcategory.id} value={subcategory.id}>
                        {subcategory.name}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="field">
                  <label htmlFor="expense-type">Tipo</label>
                  <select id="expense-type" value={form.expense_type}
                    onChange={(event) => change("expense_type", event.target.value)}>
                    <option value="fixed">Fixa</option>
                    <option value="variable">Variável</option>
                  </select>
                </div>
                <div className="field">
                  <label htmlFor="expense-method">Forma de pagamento</label>
                  <select id="expense-method" required value={form.payment_method_id}
                    onChange={(event) => change("payment_method_id", event.target.value)}>
                    <option value="">Selecione</option>
                    {methods.map((method) => (
                      <option key={method.id} value={method.id}>{method.name}</option>
                    ))}
                  </select>
                </div>
                <div className="field">
                  <label htmlFor="expense-account">Conta</label>
                  <select id="expense-account" required value={form.account_id}
                    onChange={(event) => change("account_id", event.target.value)}>
                    <option value="">Selecione</option>
                    {accounts.map((account) => (
                      <option key={account.id} value={account.id}>{account.name}</option>
                    ))}
                  </select>
                </div>
                {modal.kind === "create" && (
                  <div className="field">
                    <label htmlFor="expense-frequency">Recorrência</label>
                    <select id="expense-frequency" value={form.recurrence_frequency}
                      onChange={(event) => change("recurrence_frequency", event.target.value)}>
                      <option value="">Não recorrente</option>
                      {FREQUENCIES.map(([value, label]) => (
                        <option key={value} value={value}>{label}</option>
                      ))}
                    </select>
                  </div>
                )}
                {modal.kind === "edit" && modal.expense.recurrence_frequency && (
                  <>
                    <div className="field">
                      <label htmlFor="expense-frequency">Periodicidade</label>
                      <select id="expense-frequency" value={form.recurrence_frequency}
                        onChange={(event) => change("recurrence_frequency", event.target.value)}>
                        {FREQUENCIES.map(([value, label]) => (
                          <option key={value} value={value}>{label}</option>
                        ))}
                      </select>
                    </div>
                    <label className="configuration-checkbox">
                      <input type="checkbox" checked={form.apply_to_future}
                        onChange={(event) => change("apply_to_future", event.target.checked)} />
                      Aplicar os dados alterados às próximas despesas pendentes.
                    </label>
                  </>
                )}
                {((modal.kind === "create" && form.recurrence_frequency) ||
                  (modal.kind === "edit" && modal.expense.recurrence_frequency)) && (
                  <div className="field">
                    <label htmlFor="expense-recurrence-end">Data final (opcional)</label>
                    <input id="expense-recurrence-end" type="date"
                      value={form.recurrence_end_date}
                      onChange={(event) => change("recurrence_end_date", event.target.value)} />
                  </div>
                )}
                <div className="field income-notes">
                  <label htmlFor="expense-notes">Observações (opcional)</label>
                  <textarea id="expense-notes" maxLength="1000" value={form.notes}
                    onChange={(event) => change("notes", event.target.value)} />
                </div>
                <div className="configuration-dialog-actions">
                  <button className="button button-secondary" type="button"
                    disabled={pending} onClick={() => setModal(null)}>Cancelar</button>
                  <button className="button button-primary" disabled={pending} type="submit">
                    {pending ? "Aguarde..." : "Salvar"}
                  </button>
                </div>
              </form>
            </section>
          )}
        </div>
      )}
    </main>
  );
}
