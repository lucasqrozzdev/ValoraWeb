import { useEffect, useRef, useState } from "react";
import { configurationApi } from "../configuration/api";
import { formatIncomeDate } from "./formatting";
import MoneyField, {
  converterParaCentavos,
  formatarCentavos,
} from "../money/MoneyField";
import { incomesApi } from "./api";
import AppNavigation from "../navigation/AppNavigation";
import AdvancedSearchPanel from "../finance/AdvancedSearchPanel";
import FinancialSummary from "../finance/FinancialSummary";
import PeriodSelector from "../period/PeriodSelector";
import { getPeriodKey } from "../period/period";
import usePeriod from "../period/usePeriod";

const EMPTY_FILTERS = {
  category_id: "",
  origin_id: "",
  account_id: "",
  description: "",
  status: "",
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
  total_received_cents: 0,
  total_pending_cents: 0,
  total_expected_cents: 0,
};

function incomeRequestFilters(filters) {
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

function emptyForm(today, configuration) {
  const categories = (configuration?.categories ?? []).filter(
    (category) => category.nature === "income" && category.active,
  );
  const origins = (configuration?.income_origins ?? []).filter((origin) => origin.active);
  const accounts = (configuration?.accounts ?? []).filter((account) => account.active);
  return {
    description: "",
    amount: "",
    expected_date: today ?? "",
    received_date: today ?? "",
    category_id: categories[0] ? String(categories[0].id) : "",
    origin_id: origins[0] ? String(origins[0].id) : "",
    account_id: accounts[0] ? String(accounts[0].id) : "",
    status: "pending",
    recurrence_frequency: "",
    recurrence_end_date: "",
    notes: "",
    apply_to_future: false,
  };
}

function incomeForm(income) {
  return {
    id: income.id,
    description: income.description,
    amount: formatarCentavos(income.amount_cents, false),
    expected_date: income.expected_date,
    received_date: income.received_date ?? "",
    category_id: String(income.category_id),
    origin_id: String(income.origin_id),
    account_id: String(income.account_id),
    status: income.status,
    recurrence_frequency: income.recurrence_frequency ?? "",
    recurrence_end_date: income.recurrence_end_date ?? "",
    notes: income.notes ?? "",
    apply_to_future: false,
  };
}

export default function IncomePage({
  user,
  csrfToken,
  onLogout,
  onOpenCards,
  onOpenSettings,
  onOpenExpenses,
  onOpenDashboard,
  onNavigate,
}) {
  const [configuration, setConfiguration] = useState(null);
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
  const periodState = usePeriod(configuration?.preferences.timezone);
  const { currentPeriod, period, timeZone } = periodState;
  const visibleResult = result.periodKey === getPeriodKey(period) ? result : EMPTY_RESULT;

  async function load(nextFilters = appliedFilters, nextPeriod = period) {
    const requestId = ++loadRequest.current;
    const [incomeResult, savedConfiguration] = await Promise.all([
      incomesApi.list({
        ...incomeRequestFilters(nextFilters),
        inicio: nextPeriod.start,
        fim: nextPeriod.end,
      }),
      configurationApi.get(),
    ]);
    if (requestId !== loadRequest.current) return;
    setResult({ ...incomeResult, periodKey: getPeriodKey(nextPeriod) });
    setConfiguration(savedConfiguration);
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
    setForm((current) => ({ ...current, [field]: value }));
  }

  function openCreate() {
    setForm(emptyForm(configuration?.preferences.current_date, configuration));
    setModal({ kind: "create" });
    setError("");
    setMessage("");
  }

  function openEdit(income) {
    setForm(incomeForm(income));
    setModal({ kind: "edit", income });
    setError("");
    setMessage("");
  }

  function openReceive(income) {
    setForm({
      received_date: configuration?.preferences.current_date ?? "",
      account_id: String(income.account_id),
    });
    setModal({ kind: "receive", income });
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
    if (form.status === "received" && !form.received_date) {
      setError("Informe a data de recebimento.");
      return;
    }
    setPending(true);
    setError("");
    setMessage("");
    try {
      const payload = {
        description: form.description,
        amount_cents: amountCents,
        expected_date: form.expected_date,
        category_id: Number(form.category_id),
        origin_id: Number(form.origin_id),
        account_id: Number(form.account_id),
        notes: form.notes.trim() || null,
      };
      if (modal.kind === "create") {
        payload.status = form.status;
        payload.received_date = form.status === "received" ? form.received_date : null;
        if (form.recurrence_frequency) {
          payload.recurrence_frequency = form.recurrence_frequency;
          payload.recurrence_end_date = form.recurrence_end_date || null;
        }
        await incomesApi.create(payload, csrfToken);
      } else {
        if (modal.income.recurrence_frequency) {
          payload.recurrence_frequency = form.recurrence_frequency;
          payload.recurrence_end_date = form.recurrence_end_date || null;
          payload.apply_to_future = form.apply_to_future;
        }
        await incomesApi.update(modal.income.id, payload, csrfToken);
      }
      await load();
      setModal(null);
      setMessage(modal.kind === "create" ? "Receita cadastrada." : "Receita atualizada.");
    } catch (saveError) {
      setError(saveError.message);
    } finally {
      setPending(false);
    }
  }

  async function confirmReceipt(event) {
    event.preventDefault();
    setPending(true);
    setError("");
    try {
      await incomesApi.receive(
        modal.income.id,
        {
          received_date: form.received_date,
          account_id: Number(form.account_id),
        },
        csrfToken,
      );
      await load();
      setModal(null);
      setMessage("Recebimento confirmado; o saldo foi atualizado.");
    } catch (receiveError) {
      setError(receiveError.message);
    } finally {
      setPending(false);
    }
  }

  async function remove(income) {
    if (!window.confirm(`Excluir a receita “${income.description}”?`)) return;
    setPending(true);
    setError("");
    setMessage("");
    try {
      await incomesApi.remove(income.id, csrfToken);
      await load();
      setMessage("Receita excluída.");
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
      const generated = await incomesApi.generateRecurrences(throughDate, csrfToken);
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
    (category) => category.nature === "income" && category.active,
  );
  const origins = (configuration?.income_origins ?? []).filter((origin) => origin.active);
  const accounts = (configuration?.accounts ?? []).filter((account) => account.active);
  const overdueIncomes = visibleResult.items.filter((income) => income.status === "overdue");
  const pendingIncomes = visibleResult.items.filter((income) => income.status === "pending");
  const receivedIncomes = visibleResult.items.filter((income) => income.status === "received");

  return (
    <main className="configuration-page">
      <AppNavigation
        activePage="incomes"
        onLogout={onLogout}
        onNavigate={onNavigate}
        user={user}
      />

      <section className="configuration-content">
        <nav className="breadcrumbs" aria-label="Navegação atual">
          <span>Financeiro</span>
          <span aria-hidden="true">›</span>
          <span aria-current="page">Receitas</span>
        </nav>
        <div className="configuration-heading income-heading">
          <div>
            <h1>Receitas</h1>
            <p>Registre, acompanhe e confirme os valores recebidos.</p>
          </div>
        </div>
        <div className="finance-toolbar">
          <div className="finance-toolbar-actions">
            <button
              className="button button-primary"
              disabled={!configuration || !accounts.length || !categories.length || !origins.length}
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
              aria-controls="income-advanced-search"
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
          id="income-advanced-search"
          onClear={clearFilters}
          onSubmit={applyFilters}
          open={searchOpen}
          pending={pending}
        >
          <div className="field">
            <label htmlFor="income-filter-category">Categoria</label>
            <select id="income-filter-category" value={filters.category_id}
              onChange={(event) => setFilters({ ...filters, category_id: event.target.value })}>
              <option value="">Todas</option>
              {categories.map((category) => (
                <option key={category.id} value={category.id}>{category.name}</option>
              ))}
            </select>
          </div>
          <div className="field">
            <label htmlFor="income-filter-origin">Origem</label>
            <select id="income-filter-origin" value={filters.origin_id}
              onChange={(event) => setFilters({ ...filters, origin_id: event.target.value })}>
              <option value="">Todas</option>
              {origins.map((origin) => (
                <option key={origin.id} value={origin.id}>{origin.name}</option>
              ))}
            </select>
          </div>
          <div className="field">
            <label htmlFor="income-filter-description">Descrição</label>
            <input id="income-filter-description" maxLength="200" value={filters.description}
              onChange={(event) => setFilters({ ...filters, description: event.target.value })} />
          </div>
          <div className="field">
            <label htmlFor="income-filter-account">Conta</label>
            <select id="income-filter-account" value={filters.account_id}
              onChange={(event) => setFilters({ ...filters, account_id: event.target.value })}>
              <option value="">Todas</option>
              {accounts.map((account) => (
                <option key={account.id} value={account.id}>{account.name}</option>
              ))}
            </select>
          </div>
          <div className="field">
            <label htmlFor="income-filter-status">Situação</label>
            <select id="income-filter-status" value={filters.status}
              onChange={(event) => setFilters({ ...filters, status: event.target.value })}>
              <option value="">Todas</option>
              <option value="pending">Pendente</option>
              <option value="received">Recebida</option>
              <option value="overdue">Vencida</option>
            </select>
          </div>
          <div className="field">
            <label htmlFor="income-filter-date-from">Período inicial</label>
            <input id="income-filter-date-from" type="date" value={filters.advanced_from}
              onChange={(event) => setFilters({ ...filters, advanced_from: event.target.value })} />
          </div>
          <div className="field">
            <label htmlFor="income-filter-date-to">Período final</label>
            <input id="income-filter-date-to" type="date" value={filters.advanced_to}
              onChange={(event) => setFilters({ ...filters, advanced_to: event.target.value })} />
          </div>
          <MoneyField
            id="income-filter-min-amount"
            label="Valor mínimo (R$)"
            onChange={(value) => setFilters({ ...filters, min_amount: value })}
            value={filters.min_amount}
          />
          <MoneyField
            id="income-filter-max-amount"
            label="Valor máximo (R$)"
            onChange={(value) => setFilters({ ...filters, max_amount: value })}
            value={filters.max_amount}
          />
        </AdvancedSearchPanel>

        {(!accounts.length || !categories.length || !origins.length) && (
          <p className="configuration-notice" role="status">
            Cadastre uma conta, categoria de receita e origem antes de registrar receitas.
          </p>
        )}
        {message && <p className="form-message success" role="status">{message}</p>}
        {error && <p className="form-message error" role="alert">{error}</p>}
        <FinancialSummary
          items={[
            {
              title: "Total de receitas",
              value: formatarCentavos(visibleResult.total_amount_cents),
              detail: `${visibleResult.items.length} lançamento(s) no período`,
              icon: "total",
              tone: "primary",
            },
            {
              title: "Recebidas",
              value: formatarCentavos(visibleResult.total_received_cents ?? 0),
              detail: `${receivedIncomes.length} confirmada(s)`,
              icon: "received",
              tone: "success",
            },
            {
              title: "Pendentes",
              value: formatarCentavos(sumAmounts(pendingIncomes)),
              detail: `${pendingIncomes.length} dentro do prazo`,
              icon: "pending",
              tone: "warning",
            },
            {
              title: "Vencidas",
              value: formatarCentavos(sumAmounts(overdueIncomes)),
              detail: `${overdueIncomes.length} aguardando recebimento`,
              icon: "overdue",
              tone: "danger",
            },
          ]}
          label="Indicadores de receitas do período"
        />

        <div className="configuration-section-heading">
          <div>
            <h2>Receitas cadastradas</h2>
            <p>{visibleResult.items.length} lançamento(s) correspondentes aos filtros.</p>
          </div>
        </div>
        {listLoading && (
          <p className="period-list-loading" role="status">Carregando receitas do período…</p>
        )}
        <div className="configuration-table-wrap">
          <table className="configuration-table">
            <thead>
              <tr>
                <th>Data prevista</th><th>Descrição</th><th>Categoria</th>
                <th>Origem</th><th>Conta</th><th>Valor</th><th>Situação</th><th>Ações</th>
              </tr>
            </thead>
            <tbody>
              {visibleResult.items.map((income) => (
                <tr key={income.id}>
                  <td>{formatIncomeDate(income.expected_date)}</td>
                  <td className="primary-text">{income.description}</td>
                  <td>{income.category_name}</td>
                  <td>{income.origin_name}</td>
                  <td>{income.account_name}</td>
                  <td>{formatarCentavos(income.amount_cents)}</td>
                  <td>
                    <span className={`configuration-status ${income.status === "received"
                      ? "active" : income.status === "overdue" ? "overdue" : "inactive"}`}>
                      {income.status === "received"
                        ? "Recebida" : income.status === "overdue" ? "Vencida" : "Pendente"}
                    </span>
                  </td>
                  <td>
                    <div className="configuration-actions">
                      <button className="button button-secondary" type="button"
                        onClick={() => openEdit(income)}>Editar</button>
                      {income.status !== "received" && (
                        <button className="button button-secondary" type="button"
                          onClick={() => openReceive(income)}>Confirmar recebimento</button>
                      )}
                      <button className="button button-secondary" type="button"
                        onClick={() => remove(income)}>Excluir</button>
                    </div>
                  </td>
                </tr>
              ))}
              {!listLoading && !visibleResult.items.length && (
                <tr><td colSpan="8">Nenhuma receita encontrada para os filtros informados.</td></tr>
              )}
            </tbody>
          </table>
        </div>

        <section className="income-recurrence-tools" aria-labelledby="recurrence-generation-title">
          <div>
            <h2 id="recurrence-generation-title">Receitas recorrentes</h2>
            <p>Gere as ocorrências pendentes até uma data. Repetir a ação não duplica lançamentos.</p>
          </div>
          <div className="income-generate-control">
            <div className="field">
              <label htmlFor="through-date">Gerar até</label>
              <input id="through-date" type="date" value={throughDate}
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
          {modal.kind === "receive" ? (
            <section className="configuration-dialog" role="dialog" aria-modal="true"
              aria-labelledby="income-dialog-title">
              <div className="dialog-heading">
                <div>
                  <h2 id="income-dialog-title">Confirmar recebimento</h2>
                  <p>{modal.income.description} · {formatarCentavos(modal.income.amount_cents)}</p>
                </div>
                <button className="icon-button" type="button" aria-label="Fechar"
                  disabled={pending} onClick={() => setModal(null)}>×</button>
              </div>
              {error && <p className="form-message error" role="alert">{error}</p>}
              <form className="configuration-form" onSubmit={confirmReceipt}>
                <div className="field">
                  <label htmlFor="received-date">Data de recebimento</label>
                  <input id="received-date" type="date" required value={form.received_date}
                    onChange={(event) => change("received_date", event.target.value)} />
                </div>
                <div className="field">
                  <label htmlFor="received-account">Conta de recebimento</label>
                  <select id="received-account" required value={form.account_id}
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
                    Confirmar recebimento
                  </button>
                </div>
              </form>
            </section>
          ) : (
            <section className="configuration-dialog income-dialog" role="dialog" aria-modal="true"
              aria-labelledby="income-dialog-title">
              <div className="dialog-heading">
                <div>
                  <h2 id="income-dialog-title">
                    {modal.kind === "create" ? "Nova receita" : "Editar receita"}
                  </h2>
                  <p>Valores informados em reais; o sistema persiste centavos inteiros.</p>
                </div>
                <button className="icon-button" type="button" aria-label="Fechar"
                  disabled={pending} onClick={() => setModal(null)}>×</button>
              </div>
              {error && <p className="form-message error" role="alert">{error}</p>}
              <form className="configuration-form" onSubmit={save}>
                <div className="field">
                  <label htmlFor="income-description">Descrição</label>
                  <input id="income-description" required maxLength="200" value={form.description}
                    onChange={(event) => change("description", event.target.value)} />
                </div>
                <MoneyField
                  id="income-amount"
                  label="Valor (R$)"
                  onChange={(value) => change("amount", value)}
                  required
                  value={form.amount}
                />
                <div className="field">
                  <label htmlFor="income-expected-date">Data prevista</label>
                  <input id="income-expected-date" type="date" required value={form.expected_date}
                    onChange={(event) => change("expected_date", event.target.value)} />
                </div>
                {modal.kind === "create" && (
                  <div className="field">
                    <label htmlFor="income-status">Situação</label>
                    <select id="income-status" value={form.status}
                      onChange={(event) => change("status", event.target.value)}>
                      <option value="pending">Pendente</option>
                      <option value="received">Recebida</option>
                    </select>
                  </div>
                )}
                {modal.kind === "create" && form.status === "received" && (
                  <div className="field">
                    <label htmlFor="income-received-date">Data de recebimento</label>
                    <input id="income-received-date" type="date" required value={form.received_date}
                      onChange={(event) => change("received_date", event.target.value)} />
                  </div>
                )}
                <div className="field">
                  <label htmlFor="income-category">Categoria</label>
                  <select id="income-category" required value={form.category_id}
                    onChange={(event) => change("category_id", event.target.value)}>
                    <option value="">Selecione</option>
                    {categories.map((category) => (
                      <option key={category.id} value={category.id}>{category.name}</option>
                    ))}
                  </select>
                </div>
                <div className="field">
                  <label htmlFor="income-origin">Origem</label>
                  <select id="income-origin" required value={form.origin_id}
                    onChange={(event) => change("origin_id", event.target.value)}>
                    <option value="">Selecione</option>
                    {origins.map((origin) => (
                      <option key={origin.id} value={origin.id}>{origin.name}</option>
                    ))}
                  </select>
                </div>
                <div className="field">
                  <label htmlFor="income-account">Conta de recebimento</label>
                  <select id="income-account" required value={form.account_id}
                    onChange={(event) => change("account_id", event.target.value)}>
                    <option value="">Selecione</option>
                    {accounts.map((account) => (
                      <option key={account.id} value={account.id}>{account.name}</option>
                    ))}
                  </select>
                </div>
                {modal.kind === "create" && (
                  <div className="field">
                    <label htmlFor="income-frequency">Recorrência</label>
                    <select id="income-frequency" value={form.recurrence_frequency}
                      onChange={(event) => change("recurrence_frequency", event.target.value)}>
                      <option value="">Não recorrente</option>
                      {FREQUENCIES.map(([value, label]) => (
                        <option key={value} value={value}>{label}</option>
                      ))}
                    </select>
                  </div>
                )}
                {modal.kind === "edit" && modal.income.recurrence_frequency && (
                  <>
                    <div className="field">
                      <label htmlFor="income-frequency">Periodicidade</label>
                      <select id="income-frequency" value={form.recurrence_frequency}
                        onChange={(event) => change("recurrence_frequency", event.target.value)}>
                        {FREQUENCIES.map(([value, label]) => (
                          <option key={value} value={value}>{label}</option>
                        ))}
                      </select>
                    </div>
                    <label className="configuration-checkbox">
                      <input type="checkbox" checked={form.apply_to_future}
                        onChange={(event) => change("apply_to_future", event.target.checked)} />
                      Aplicar os dados alterados às próximas receitas pendentes.
                    </label>
                  </>
                )}
                {((modal.kind === "create" && form.recurrence_frequency) ||
                  (modal.kind === "edit" && modal.income.recurrence_frequency)) && (
                  <div className="field">
                    <label htmlFor="income-recurrence-end">Data final (opcional)</label>
                    <input id="income-recurrence-end" type="date" value={form.recurrence_end_date}
                      onChange={(event) => change("recurrence_end_date", event.target.value)} />
                  </div>
                )}
                <div className="field income-notes">
                  <label htmlFor="income-notes">Observações (opcional)</label>
                  <textarea id="income-notes" maxLength="1000" value={form.notes}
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
