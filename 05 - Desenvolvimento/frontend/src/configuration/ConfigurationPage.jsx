import { useEffect, useState } from "react";
import { authApi } from "../auth/api";
import { configurationApi } from "./api";
import { formatDate } from "./formatting";
import DateField from "../dates/DateField";
import AppNavigation from "../navigation/AppNavigation";
import MoneyField, {
  converterParaCentavos,
  formatarCentavos,
} from "../money/MoneyField";

const TABS = [
  ["accounts", "Contas e carteiras"],
  ["categories", "Categorias"],
  ["auxiliary", "Cadastros auxiliares"],
  ["preferences", "Preferências"],
  ["privacy", "Privacidade e dados"],
];
const AUXILIARIES = [
  ["income_origins", "Origem de receita"],
  ["payment_methods", "Forma de pagamento"],
  ["investment_types", "Tipo de investimento"],
  ["institutions", "Instituição financeira"],
];
const ENTITY_NAMES = {
  accounts: "conta",
  categories: "categoria",
  subcategories: "subcategoria",
  income_origins: "origem de receita",
  payment_methods: "forma de pagamento",
  investment_types: "tipo de investimento",
  institutions: "instituição financeira",
};
const FEMININE_ENTITIES = new Set([
  "accounts",
  "categories",
  "subcategories",
  "income_origins",
  "payment_methods",
  "institutions",
]);

function dateToday() {
  return new Date().toISOString().slice(0, 10);
}

function StatusBadge({ active }) {
  return (
    <span className={`configuration-status ${active ? "active" : "inactive"}`}>
      {active ? "Ativa" : "Desativada"}
    </span>
  );
}

function ItemActions({ item, onEdit, onDelete, onToggle }) {
  return (
    <div className="configuration-actions">
      <button className="button button-secondary" onClick={onEdit} type="button">
        Editar
      </button>
      {item.active ? (
        <button className="button button-secondary" onClick={onDelete} type="button">
          Excluir
        </button>
      ) : (
        <button className="button button-secondary" onClick={onToggle} type="button">
          Reativar
        </button>
      )}
    </div>
  );
}

export default function ConfigurationPage({
  user,
  csrfToken,
  onLogout,
  onOpenCards,
  onOpenIncomes,
  onOpenExpenses,
  onOpenInvestments,
  onOpenDebts,
  onOpenDashboard,
  onNavigate,
  onAccountClosed,
  errorMessage: sessionError,
}) {
  const [tab, setTab] = useState("accounts");
  const [data, setData] = useState(null);
  const [transfers, setTransfers] = useState([]);
  const [modal, setModal] = useState(null);
  const [form, setForm] = useState({});
  const [pending, setPending] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState(sessionError ?? "");
  const [closurePassword, setClosurePassword] = useState("");

  async function load() {
    const [configuration, accountTransfers] = await Promise.all([
      configurationApi.get(),
      configurationApi.transfers(),
    ]);
    setData(configuration);
    setTransfers(accountTransfers);
  }

  useEffect(() => {
    load().catch((loadError) => setError(loadError.message));
  }, []);

  function openForm(kind, item = null, extra = {}) {
    let initial = item ? { ...item } : { ...extra };
    if (kind === "accounts") {
      initial = {
        ...initial,
        kind: initial.kind ?? "account",
        opening_balance: formatarCentavos(initial.opening_balance_cents ?? 0, false),
        opening_balance_date: initial.opening_balance_date ?? data?.preferences.current_date ?? dateToday(),
      };
    }
    if (kind === "transfers") {
      initial = {
        ...initial,
        transfer_date: data?.preferences.current_date ?? dateToday(),
        amount: "",
      };
    }
    setForm(initial);
    setModal({ kind, item });
    setError("");
    setMessage("");
  }

  function change(field, value) {
    setForm((current) => ({ ...current, [field]: value }));
  }

  async function savePreferences(event) {
    event.preventDefault();
    setPending(true);
    setError("");
    setMessage("");
    try {
      await configurationApi.updatePreferences(
        { timezone: form.timezone ?? data.preferences.timezone },
        csrfToken,
      );
      await load();
      setMessage("Preferências salvas.");
    } catch (saveError) {
      setError(saveError.message);
    } finally {
      setPending(false);
    }
  }

  async function save(event) {
    event.preventDefault();
    if (!modal) return;
    setPending(true);
    setError("");
    setMessage("");
    try {
      if (modal.kind === "transfers") {
        const amount = converterParaCentavos(form.amount);
        if (amount === null || amount < 1) {
          setError("Informe um valor positivo com até duas casas decimais.");
          return;
        }
        await configurationApi.createTransfer(
          {
            source_account_id: Number(form.source_account_id),
            destination_account_id: Number(form.destination_account_id),
            amount_cents: amount,
            transfer_date: form.transfer_date,
          },
          csrfToken,
        );
      } else {
        const payload = { ...form };
        delete payload.id;
        delete payload.user_id;
        delete payload.active;
        delete payload.created_at;
        delete payload.updated_at;
        delete payload.subcategories;
        if (modal.kind === "accounts") {
          const openingBalance = converterParaCentavos(form.opening_balance);
          if (openingBalance === null) {
            setError("Informe um saldo inicial válido com até duas casas decimais.");
            return;
          }
          payload.opening_balance_cents = openingBalance;
          delete payload.opening_balance;
          delete payload.current_balance_cents;
        }
        if (modal.kind === "payment_methods") {
          payload.is_credit_card = Boolean(form.is_credit_card);
        }
        if (modal.kind === "subcategories") {
          payload.category_id = Number(form.category_id);
        }
        delete payload.entity;
        delete payload.label;
        if (modal.item) {
          await configurationApi.update(
            modal.kind,
            modal.item.id,
            payload,
            csrfToken,
          );
        } else {
          await configurationApi.create(modal.kind, payload, csrfToken);
        }
      }
      await load();
      setModal(null);
      setMessage("Alterações salvas.");
    } catch (saveError) {
      setError(saveError.message);
    } finally {
      setPending(false);
    }

  }

  async function removeItem(entity, item) {
    const subcategoryNote = entity === "categories" && item.subcategories?.length
      ? " As subcategorias sem movimentações também serão excluídas."
      : "";
    if (!window.confirm(`Excluir ${ENTITY_NAMES[entity]} “${item.name}”?${subcategoryNote}`)) return;
    setError("");
    setMessage("");
    try {
      await configurationApi.delete(entity, item.id, csrfToken);
      await load();
      setMessage("Cadastro excluído.");
    } catch (deleteError) {
      if (deleteError.canDeactivate) {
        const shouldDeactivate = window.confirm(
          `${deleteError.message}\n\nDeseja desativar este cadastro?`,
        );
        if (!shouldDeactivate) {
          setError(deleteError.message);
          return;
        }
        try {
          await configurationApi.setActive(entity, item.id, false, csrfToken);
          await load();
          setMessage("Cadastro desativado; o histórico foi preservado.");
        } catch (deactivateError) {
          setError(deactivateError.message);
        }
      } else {
        setError(deleteError.message);
      }
    }
  }

  async function toggleActive(entity, item, active) {
    setError("");
    setMessage("");
    try {
      await configurationApi.setActive(entity, item.id, active, csrfToken);
      await load();
      setMessage(active ? "Cadastro reativado." : "Cadastro desativado.");
    } catch (toggleError) {
      setError(toggleError.message);
    }
  }

  async function submitLogout() {
    setPending(true);
    try {
      await onLogout();
    } finally {
      setPending(false);
    }
  }

  async function exportData() {
    setError("");
    setMessage("");
    try {
      const file = await authApi.exportData();
      const url = URL.createObjectURL(file);
      const link = document.createElement("a");
      link.href = url;
      link.download = "valora-dados.json";
      document.body.append(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
      setMessage("Exportação dos seus dados iniciada.");
    } catch (exportError) {
      setError(exportError.message);
    }
  }

  async function closeAccount(event) {
    event.preventDefault();
    if (!window.confirm(
      "Encerrar a conta apagará permanentemente seus dados financeiros e o histórico. " +
      "Exporte seus dados antes de continuar. Deseja prosseguir?",
    )) return;

    setPending(true);
    setError("");
    setMessage("");
    try {
      const result = await authApi.closeAccount(closurePassword, csrfToken);
      onAccountClosed?.(result);
    } catch (closeError) {
      setError(closeError.message);
    } finally {
      setPending(false);
    }
  }

  if (!data) {
    return (
      <main className="configuration-page">
        <section className="configuration-content">
          {error ? (
            <p className="form-message error" role="alert">{error}</p>
          ) : (
            <p role="status">Carregando configurações...</p>
          )}
        </section>
      </main>
    );
  }

  const accounts = data.accounts ?? [];
  const categories = data.categories ?? [];
  const auxiliaryRows = AUXILIARIES.flatMap(([entity, label]) =>
    (data[entity] ?? []).map((item) => ({ ...item, entity, label })),
  );

  return (
    <main className="configuration-page">
      <AppNavigation
        activePage="configuration"
        onLogout={submitLogout}
        onNavigate={onNavigate}
        user={user}
      />

      <section className="configuration-content">
        <div className="configuration-heading">
          <div>
            <h1>Cadastros e configurações</h1>
            <p>Gerencie contas, categorias e preferências do Valora.</p>
          </div>
        </div>
        {message && <p className="form-message success" role="status">{message}</p>}
        {error && <p className="form-message error" role="alert">{error}</p>}

        <nav className="configuration-tabs" aria-label="Configurações">
          {TABS.map(([id, label]) => (
            <button
              aria-current={tab === id ? "page" : undefined}
              className={tab === id ? "selected" : ""}
              key={id}
              onClick={() => setTab(id)}
              type="button"
            >
              {label}
            </button>
          ))}
        </nav>

        {tab === "accounts" && (
          <>
            <div className="configuration-section-heading">
              <div>
                <h2>Contas bancárias e carteiras</h2>
                <p>Saldo consolidado: {formatarCentavos(data.total_balance_cents)}</p>
              </div>
              <button
                className="button button-primary"
                onClick={() => openForm("accounts")}
                type="button"
              >
                + Nova conta
              </button>
            </div>
            <div className="configuration-table-wrap">
              <table className="configuration-table">
                <thead><tr>
                  <th>Nome</th><th>Tipo</th><th>Instituição</th>
                  <th>Saldo inicial</th><th>Saldo atual</th><th>Situação</th><th>Ações</th>
                </tr></thead>
                <tbody>
                  {accounts.map((account) => (
                    <tr key={account.id}>
                      <td className="primary-text">{account.name}</td>
                      <td>{account.kind === "wallet" ? "Carteira" : "Conta bancária"}</td>
                      <td>{account.institution || "—"}</td>
                      <td>{formatarCentavos(account.opening_balance_cents)}</td>
                      <td>{formatarCentavos(account.current_balance_cents)}</td>
                      <td><StatusBadge active={Boolean(account.active)} /></td>
                      <td><ItemActions
                        item={account}
                        onEdit={() => openForm("accounts", account)}
                        onDelete={() => removeItem("accounts", account)}
                        onToggle={() => toggleActive("accounts", account, true)}
                      /></td>
                    </tr>
                  ))}
                  {!accounts.length && <tr><td colSpan="7">Nenhuma conta cadastrada.</td></tr>}
                </tbody>
              </table>
            </div>
            <div className="configuration-section-heading transfer-heading">
              <div>
                <h2>Transferência entre contas</h2>
                <p>Transferências não são receitas nem despesas.</p>
              </div>
              <button
                className="button button-secondary"
                disabled={accounts.filter((account) => account.active).length < 2}
                onClick={() => openForm("transfers")}
                type="button"
              >
                Registrar transferência
              </button>
            </div>
            <div className="configuration-table-wrap">
              <table className="configuration-table">
                <thead><tr><th>Data</th><th>Origem</th><th>Destino</th><th>Valor</th></tr></thead>
                <tbody>
                  {transfers.map((transfer) => (
                    <tr key={transfer.id}>
                      <td>{formatDate(transfer.transfer_date)}</td>
                      <td>{transfer.source_account_name}</td>
                      <td>{transfer.destination_account_name}</td>
                      <td>{formatarCentavos(transfer.amount_cents)}</td>
                    </tr>
                  ))}
                  {!transfers.length && <tr><td colSpan="4">Nenhuma transferência registrada.</td></tr>}
                </tbody>
              </table>
            </div>
          </>
        )}

        {tab === "categories" && (
          <>
            <div className="configuration-section-heading">
              <div>
                <h2>Categorias e subcategorias</h2>
                <p>Cadastros vinculados permanecem no histórico quando desativados.</p>
              </div>
              <button
                className="button button-primary"
                onClick={() => openForm("categories", null, { nature: "expense" })}
                type="button"
              >
                + Nova categoria
              </button>
            </div>
            <div className="configuration-table-wrap">
              <table className="configuration-table">
                <thead><tr><th>Nome</th><th>Natureza</th><th>Situação</th><th>Subcategorias</th><th>Ações</th></tr></thead>
                <tbody>
                  {categories.map((category) => (
                    <tr key={category.id}>
                      <td className="primary-text">{category.name}</td>
                      <td>{category.nature === "income" ? "Receita" : "Despesa"}</td>
                      <td><StatusBadge active={Boolean(category.active)} /></td>
                      <td>{category.subcategories?.length ?? 0}</td>
                      <td><div className="configuration-actions">
                        <button className="button button-secondary" onClick={() => openForm("categories", category)} type="button">Editar</button>
                        <button className="button button-secondary" disabled={!category.active} onClick={() => openForm("subcategories", null, { category_id: category.id })} type="button">+ Subcategoria</button>
                        {category.active
                          ? <button className="button button-secondary" onClick={() => removeItem("categories", category)} type="button">Excluir</button>
                          : <button className="button button-secondary" onClick={() => toggleActive("categories", category, true)} type="button">Reativar</button>}
                      </div></td>
                    </tr>
                  ))}
                  {!categories.length && <tr><td colSpan="5">Nenhuma categoria cadastrada.</td></tr>}
                </tbody>
              </table>
            </div>
            <div className="configuration-table-wrap subcategory-table-wrap">
              <table className="configuration-table">
                <thead><tr><th>Subcategoria</th><th>Categoria</th><th>Situação</th><th>Ações</th></tr></thead>
                <tbody>
                  {categories.flatMap((category) =>
                    (category.subcategories ?? []).map((subcategory) => (
                      <tr key={subcategory.id}>
                        <td>{subcategory.name}</td><td>{category.name}</td>
                        <td><StatusBadge active={Boolean(subcategory.active)} /></td>
                        <td><ItemActions
                          item={subcategory}
                          onEdit={() => openForm("subcategories", subcategory)}
                          onDelete={() => removeItem("subcategories", subcategory)}
                          onToggle={() => toggleActive("subcategories", subcategory, true)}
                        /></td>
                      </tr>
                    )),
                  )}
                  {!categories.some((category) => category.subcategories?.length) &&
                    <tr><td colSpan="4">Nenhuma subcategoria cadastrada.</td></tr>}
                </tbody>
              </table>
            </div>
          </>
        )}

        {tab === "auxiliary" && (
          <>
            <div className="configuration-section-heading">
              <div>
                <h2>Cadastros auxiliares</h2>
                <p>Origens, formas de pagamento, tipos de investimento e instituições.</p>
              </div>
              <button
                className="button button-primary"
                onClick={() => openForm("income_origins")}
                type="button"
              >
                + Novo cadastro
              </button>
            </div>
            <div className="configuration-table-wrap">
              <table className="configuration-table">
                <thead><tr><th>Nome</th><th>Tipo</th><th>Situação</th><th>Ações</th></tr></thead>
                <tbody>
                  {auxiliaryRows.map((item) => (
                    <tr key={`${item.entity}-${item.id}`}>
                      <td className="primary-text">{item.name}</td><td>{item.label}</td>
                      <td><StatusBadge active={Boolean(item.active)} /></td>
                      <td><ItemActions
                        item={item}
                        onEdit={() => openForm(item.entity, item)}
                        onDelete={() => removeItem(item.entity, item)}
                        onToggle={() => toggleActive(item.entity, item, true)}
                      /></td>
                    </tr>
                  ))}
                  {!auxiliaryRows.length && <tr><td colSpan="4">Nenhum cadastro auxiliar.</td></tr>}
                </tbody>
              </table>
            </div>
            <p className="configuration-notice">
              Cadastros vinculados são desativados, não excluídos; os históricos são preservados.
            </p>
          </>
        )}

        {tab === "preferences" && (
          <div className="configuration-preferences">
            <section className="configuration-card">
              <h2>Preferências de exibição</h2>
              <form onSubmit={savePreferences}>
                <div className="field">
                  <label htmlFor="timezone">Fuso horário IANA</label>
                  <input
                    autoComplete="off"
                    id="timezone"
                    maxLength="80"
                    onChange={(event) => change("timezone", event.target.value)}
                    placeholder="America/Sao_Paulo"
                    required
                    value={form.timezone ?? data.preferences.timezone}
                  />
                  <span className="configuration-help">
                    Exemplo: America/Sao_Paulo. A data atual exibida considera este fuso.
                  </span>
                </div>
                <div className="field">
                  <label htmlFor="currency">Moeda</label>
                  <input disabled id="currency" value="Real brasileiro (BRL)" />
                </div>
                <div className="field">
                  <label htmlFor="date-format">Formato de data</label>
                  <input disabled id="date-format" value="DD/MM/AAAA" />
                </div>
                <p className="configuration-help">
                  Data atual neste fuso: {formatDate(data.preferences.current_date)}
                </p>
                <button className="button button-primary" disabled={pending} type="submit">
                  Salvar preferências
                </button>
              </form>
            </section>
          </div>
        )}

        {tab === "privacy" && (
          <div className="configuration-preferences privacy-settings">
            <section className="configuration-card">
              <h2>Seus dados pessoais</h2>
              <p className="configuration-help">
                Exporte uma cópia dos dados vinculados à sua conta em formato JSON.
                A exportação inclui seus registros financeiros e não inclui senhas,
                tokens de sessão ou links de recuperação.
              </p>
              <button
                className="button button-secondary"
                onClick={exportData}
                type="button"
              >
                Baixar meus dados
              </button>
            </section>
            <section className="configuration-card privacy-danger">
              <h2>Encerrar e apagar conta</h2>
              <p className="configuration-help">
                A ação é permanente e remove os dados da conta, inclusive registros
                financeiros e sessões. Backups anteriores serão purgados e um novo
                backup será criado sem os dados removidos.
              </p>
              <form onSubmit={closeAccount}>
                <div className="field">
                  <label htmlFor="closure-password">Confirme sua senha</label>
                  <input
                    autoComplete="current-password"
                    id="closure-password"
                    onChange={(event) => setClosurePassword(event.target.value)}
                    required
                    type="password"
                    value={closurePassword}
                  />
                </div>
                <button
                  className="button button-danger"
                  disabled={pending}
                  type="submit"
                >
                  {pending ? "Aguarde..." : "Encerrar e apagar conta"}
                </button>
              </form>
            </section>
          </div>
        )}
      </section>

      {modal && (
        <div className="dialog-backdrop" onMouseDown={(event) => {
          if (event.target === event.currentTarget) setModal(null);
        }}>
          <section
            aria-labelledby="configuration-dialog-title"
            aria-modal="true"
            className="configuration-dialog"
            role="dialog"
          >
            <div className="dialog-heading">
              <div>
                <h2 id="configuration-dialog-title">{dialogTitle(modal)}</h2>
                <p>Os valores monetários são armazenados em centavos.</p>
              </div>
              <button
                aria-label="Fechar"
                className="icon-button"
                onClick={() => setModal(null)}
                type="button"
              >
                ×
              </button>
            </div>
            {error && <p className="form-message error" role="alert">{error}</p>}
            <form className="configuration-form" onSubmit={save}>
              {modal.kind === "accounts" && (
                <>
                  <TextField id="name" label="Nome da conta" value={form.name ?? ""} onChange={(value) => change("name", value)} required />
                  <div className="field">
                    <label htmlFor="kind">Tipo</label>
                    <select id="kind" onChange={(event) => change("kind", event.target.value)} value={form.kind ?? "account"}>
                      <option value="account">Conta bancária</option><option value="wallet">Carteira</option>
                    </select>
                  </div>
                  <TextField id="institution" label="Instituição (opcional)" value={form.institution ?? ""} onChange={(value) => change("institution", value)} />
                  <MoneyField id="opening_balance" label="Saldo inicial (R$)" value={form.opening_balance ?? "0,00"} onChange={(value) => change("opening_balance", value)} required />
                  <TextField id="opening_balance_date" label="Data do saldo inicial" type="date" value={form.opening_balance_date ?? ""} onChange={(value) => change("opening_balance_date", value)} required />
                </>
              )}
              {modal.kind === "categories" && (
                <>
                  <TextField id="name" label="Nome" value={form.name ?? ""} onChange={(value) => change("name", value)} required />
                  <div className="field">
                    <label htmlFor="nature">Natureza</label>
                    <select id="nature" onChange={(event) => change("nature", event.target.value)} value={form.nature ?? "expense"}>
                      <option value="expense">Despesa</option><option value="income">Receita</option>
                    </select>
                  </div>
                </>
              )}
              {modal.kind === "subcategories" && (
                <>
                  <TextField id="name" label="Nome" value={form.name ?? ""} onChange={(value) => change("name", value)} required />
                  <div className="field">
                    <label htmlFor="category_id">Categoria</label>
                    <select id="category_id" onChange={(event) => change("category_id", event.target.value)} value={form.category_id ?? ""} required>
                      <option value="">Selecione</option>
                      {categories.filter((category) => category.active).map((category) => (
                        <option key={category.id} value={category.id}>{category.name}</option>
                      ))}
                    </select>
                  </div>
                </>
              )}
              {AUXILIARIES.some(([entity]) => entity === modal.kind) && (
                <>
                  <TextField id="name" label="Nome" value={form.name ?? ""} onChange={(value) => change("name", value)} required />
                  <div className="field">
                    <label htmlFor="auxiliary-kind">Tipo de cadastro</label>
                    <select
                      id="auxiliary-kind"
                      onChange={(event) => {
                        const nextKind = event.target.value;
                        setModal({ kind: nextKind, item: null });
                        setForm({ name: form.name ?? "" });
                      }}
                      value={modal.kind}
                    >
                      {AUXILIARIES.map(([entity, label]) => <option key={entity} value={entity}>{label}</option>)}
                    </select>
                  </div>
                  {modal.kind === "payment_methods" && (
                    <label className="configuration-checkbox">
                      <input
                        checked={Boolean(form.is_credit_card)}
                        onChange={(event) => change("is_credit_card", event.target.checked)}
                        type="checkbox"
                      />
                      Forma de pagamento de cartão de crédito
                    </label>
                  )}
                </>
              )}
              {modal.kind === "transfers" && (
                <>
                  <div className="field">
                    <label htmlFor="source_account_id">Conta de origem</label>
                    <select id="source_account_id" onChange={(event) => change("source_account_id", event.target.value)} value={form.source_account_id ?? ""} required>
                      <option value="">Selecione</option>
                      {accounts.filter((account) => account.active).map((account) => <option key={account.id} value={account.id}>{account.name}</option>)}
                    </select>
                  </div>
                  <div className="field">
                    <label htmlFor="destination_account_id">Conta de destino</label>
                    <select id="destination_account_id" onChange={(event) => change("destination_account_id", event.target.value)} value={form.destination_account_id ?? ""} required>
                      <option value="">Selecione</option>
                      {accounts.filter((account) => account.active).map((account) => <option key={account.id} value={account.id}>{account.name}</option>)}
                    </select>
                  </div>
                  <MoneyField id="amount" label="Valor (R$)" value={form.amount ?? ""} onChange={(value) => change("amount", value)} required />
                  <TextField id="transfer_date" label="Data" type="date" value={form.transfer_date ?? ""} onChange={(value) => change("transfer_date", value)} required />
                </>
              )}
              <div className="configuration-dialog-actions">
                <button className="button button-secondary" onClick={() => setModal(null)} type="button">Cancelar</button>
                <button className="button button-primary" disabled={pending} type="submit">{pending ? "Salvando..." : "Salvar"}</button>
              </div>
            </form>
          </section>
        </div>
      )}
    </main>
  );
}

function TextField({ id, label, value, onChange, type = "text", required = false, inputMode }) {
  if (type === "date") {
    return (
      <div className="field">
        <label htmlFor={id}>{label}</label>
        <DateField id={id} onChange={onChange} required={required} value={value} />
      </div>
    );
  }

  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      <input
        id={id}
        inputMode={inputMode}
        onChange={(event) => onChange(event.target.value)}
        required={required}
        type={type}
        value={value}
      />
    </div>
  );
}

function dialogTitle(modal) {
  if (modal.kind === "transfers") return "Transferência entre contas";
  const name = ENTITY_NAMES[modal.kind] ?? "cadastro";
  if (modal.item) return `Editar ${name}`;
  return `${FEMININE_ENTITIES.has(modal.kind) ? "Nova" : "Novo"} ${name}`;
}
