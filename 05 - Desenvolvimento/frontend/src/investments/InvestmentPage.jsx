import { useEffect, useState } from "react";
import {
  configurationApi,
  ensureActiveConfigurationItem,
} from "../configuration/api";
import DateField from "../dates/DateField";
import { formatIncomeDate } from "../incomes/formatting";
import MoneyField, {
  converterParaCentavos,
  formatarCentavos,
} from "../money/MoneyField";
import AppNavigation from "../navigation/AppNavigation";
import { investmentsApi } from "./api";

function emptyInvestment(configuration) {
  const types = (configuration?.investment_types ?? []).filter((item) => item.active);
  const institutions = (configuration?.institutions ?? []).filter((item) => item.active);
  const defaultType = types.find(
    (item) => item.name.trim().toLocaleLowerCase("pt-BR") === "outros",
  ) ?? types[0];
  return {
    description: "",
    type_id: defaultType ? String(defaultType.id) : "",
    institution_id: institutions[0] ? String(institutions[0].id) : "",
    opening_balance: "0,00",
  };
}

function movementLabel(type) {
  return {
    deposit: "Aporte",
    withdrawal: "Resgate",
    earnings: "Rendimento",
  }[type] ?? type;
}

export default function InvestmentPage({
  user,
  csrfToken,
  onLogout,
  onOpenSettings,
  onOpenExpenses,
  onOpenDebts,
  onOpenDashboard,
  onNavigate,
}) {
  const [configuration, setConfiguration] = useState(null);
  const [result, setResult] = useState({
    items: [],
    groups_by_type: [],
    groups_by_institution: [],
    total_position_cents: 0,
  });
  const [modal, setModal] = useState(null);
  const [form, setForm] = useState({});
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  async function load() {
    const [investmentResult, savedConfiguration] = await Promise.all([
      investmentsApi.list(),
      configurationApi.get(),
    ]);
    setResult(investmentResult);
    setConfiguration(savedConfiguration);
  }

  useEffect(() => {
    load().catch((loadError) => setError(loadError.message));
  }, []);

  function change(field, value) {
    setForm((current) => ({ ...current, [field]: value }));
  }

  async function openInvestment() {
    setError("");
    setMessage("");
    setPending(true);
    try {
      let needsConfigurationRefresh = false;
      if (!types.length) {
        await ensureActiveConfigurationItem(
          configuration,
          "investment_types",
          "Outros",
          csrfToken,
        );
        needsConfigurationRefresh = true;
      }
      if (!institutions.length) {
        await ensureActiveConfigurationItem(
          configuration,
          "institutions",
          "Não informada",
          csrfToken,
        );
        needsConfigurationRefresh = true;
      }
      const nextConfiguration = needsConfigurationRefresh
        ? await configurationApi.get()
        : configuration;
      if (needsConfigurationRefresh) setConfiguration(nextConfiguration);
      setForm(emptyInvestment(nextConfiguration));
      setModal({ kind: "investment" });
    } catch (openError) {
      setError(openError.message);
    } finally {
      setPending(false);
    }
    setMessage("");
  }

  function openMovement(investment) {
    setForm({
      movement_type: "deposit",
      movement_date: configuration?.preferences.current_date ?? "",
      amount: "",
      account_id: String(
        (configuration?.accounts ?? []).find((item) => item.active)?.id ?? "",
      ),
      notes: "",
    });
    setModal({ kind: "movement", investment });
    setError("");
  }

  function openEditMovement(investment, movement) {
    setForm({
      movement_type: movement.movement_type,
      movement_date: movement.movement_date,
      amount: formatarCentavos(movement.amount_cents, false),
      account_id: movement.account_id ? String(movement.account_id) : "",
      notes: movement.notes ?? "",
    });
    setModal({ kind: "edit-movement", investment, movement });
    setError("");
  }

  async function save(event) {
    event.preventDefault();
    const amount = converterParaCentavos(
      modal.kind === "investment" ? form.opening_balance : form.amount,
    );
    const openingBalance = modal.kind === "investment"
      ? form.opening_balance.trim() ? amount : 0
      : null;
    if (
      (modal.kind === "investment" && openingBalance === null)
      || (modal.kind !== "investment" && (amount === null || amount < 1))
    ) {
      setError(
        modal.kind === "investment"
          ? "Informe um saldo inicial válido ou deixe o campo vazio."
          : "Informe um valor positivo de até R$ 999.999.999,99.",
      );
      return;
    }

    setPending(true);
    setError("");
    setMessage("");
    try {
      if (modal.kind === "investment") {
        await investmentsApi.create(
          {
            description: form.description,
            type_id: Number(form.type_id),
            institution_id: Number(form.institution_id),
            ...(form.opening_balance.trim()
              ? { opening_balance_cents: openingBalance }
              : {}),
          },
          csrfToken,
        );
      } else {
        const payload = {
          movement_date: form.movement_date,
          amount_cents: amount,
          account_id: form.movement_type === "earnings"
            ? null
            : Number(form.account_id),
          notes: form.notes.trim() || null,
        };
        if (modal.kind === "movement") {
          payload.movement_type = form.movement_type;
          await investmentsApi.createMovement(
            modal.investment.id,
            payload,
            csrfToken,
          );
        } else {
          await investmentsApi.updateMovement(
            modal.investment.id,
            modal.movement.id,
            payload,
            csrfToken,
          );
        }
      }
      await load();
      setModal(null);
      setMessage(
        modal.kind === "investment"
          ? "Investimento cadastrado."
          : modal.kind === "movement"
            ? "Movimentação registrada."
            : "Movimentação atualizada.",
      );
    } catch (saveError) {
      setError(saveError.message);
    } finally {
      setPending(false);
    }
  }

  async function removeMovement(investment, movement) {
    if (!window.confirm(`Excluir esta movimentação de ${movementLabel(movement.movement_type).toLowerCase()}?`)) {
      return;
    }
    setPending(true);
    setError("");
    setMessage("");
    try {
      await investmentsApi.removeMovement(
        investment.id,
        movement.id,
        csrfToken,
      );
      await load();
      setMessage("Movimentação excluída; posição e saldo da conta atualizados.");
    } catch (removeError) {
      setError(removeError.message);
    } finally {
      setPending(false);
    }
  }

  const types = (configuration?.investment_types ?? []).filter((item) => item.active);
  const institutions = (configuration?.institutions ?? []).filter((item) => item.active);
  const accounts = (configuration?.accounts ?? []).filter((item) => item.active);
  const usesAccount = form.movement_type !== "earnings";

  return (
    <main className="configuration-page">
      <AppNavigation
        activePage="investments"
        onLogout={onLogout}
        onNavigate={onNavigate}
        user={user}
      />

      <section className="configuration-content">
        <div className="configuration-heading income-heading">
          <div>
            <h1>Investimentos</h1>
            <p>Acompanhe posições e movimentações informadas por você.</p>
          </div>
          <button className="button button-primary" disabled={!configuration || pending}
            onClick={openInvestment} type="button">+ Novo investimento</button>
        </div>
        {message && <p className="form-message success" role="status">{message}</p>}
        {error && !modal && <p className="form-message error" role="alert">{error}</p>}
        <p className="configuration-notice">
          Posições e rendimentos são estimativas baseadas nos dados informados por você;
          o Valora não consulta instituições financeiras.
        </p>

        <section className="configuration-section">
          <div className="configuration-section-heading">
            <div>
              <h2>Posição por tipo e instituição</h2>
              <p>Posição = saldo inicial + aportes − resgates + rendimentos.</p>
            </div>
            <strong>{formatarCentavos(result.total_position_cents)}</strong>
          </div>
          <p className="configuration-notice">
            Relatório de posição: saldos e rendimentos são informados pelo usuário e
            não sincronizados com instituições financeiras.
          </p>
          <div className="configuration-table-wrap">
            <table className="configuration-table">
              <thead><tr><th>Posição por tipo</th><th>Total</th></tr></thead>
              <tbody>
                {result.groups_by_type.map((group) => (
                  <tr key={group.type_id}>
                    <td>{group.type_name}</td>
                    <td>{formatarCentavos(group.position_cents)}</td>
                  </tr>
                ))}
                {!result.groups_by_type.length && <tr><td colSpan="2">Nenhum investimento cadastrado.</td></tr>}
              </tbody>
            </table>
          </div>
          <div className="configuration-table-wrap">
            <table className="configuration-table">
              <thead><tr><th>Posição por instituição</th><th>Total</th></tr></thead>
              <tbody>
                {result.groups_by_institution.map((group) => (
                  <tr key={group.institution_id}>
                    <td>{group.institution_name}</td>
                    <td>{formatarCentavos(group.position_cents)}</td>
                  </tr>
                ))}
                {!result.groups_by_institution.length && <tr><td colSpan="2">Nenhum investimento cadastrado.</td></tr>}
              </tbody>
            </table>
          </div>
        </section>

        <section className="configuration-section">
          <div className="configuration-section-heading">
            <div>
              <h2>Carteira</h2>
              <p>Rendimentos aumentam a posição e não movimentam o saldo das contas.</p>
            </div>
          </div>
          {result.items.map((investment) => (
            <article className="configuration-subsection" key={investment.id}>
              <div className="configuration-section-heading">
                <div>
                  <h3>{investment.description}</h3>
                  <p>{investment.type_name} · {investment.institution_name}</p>
                </div>
                <div className="configuration-actions">
                  <strong>{formatarCentavos(investment.position_cents)}</strong>
                  <button className="button button-secondary" disabled={pending}
                    onClick={() => openMovement(investment)} type="button">
                    Registrar movimentação
                  </button>
                </div>
              </div>
              <p>
                Aportes {formatarCentavos(investment.deposits_cents)} · Resgates{" "}
                {formatarCentavos(investment.withdrawals_cents)} · Rendimentos{" "}
                {formatarCentavos(investment.earnings_cents)}
              </p>
              <div className="configuration-table-wrap">
                <table className="configuration-table">
                  <thead><tr><th>Data</th><th>Movimentação</th><th>Valor</th><th>Conta</th><th>Ações</th></tr></thead>
                  <tbody>
                    {investment.movements.map((movement) => (
                      <tr key={movement.id}>
                        <td>{formatIncomeDate(movement.movement_date)}</td>
                        <td>{movementLabel(movement.movement_type)}</td>
                        <td>{formatarCentavos(movement.amount_cents)}</td>
                        <td>{movement.account_name ?? "—"}</td>
                        <td>
                          <div className="configuration-actions">
                            <button className="button button-secondary" disabled={pending}
                              onClick={() => openEditMovement(investment, movement)} type="button">
                              Editar
                            </button>
                            <button className="button button-secondary" disabled={pending}
                              onClick={() => removeMovement(investment, movement)} type="button">
                              Excluir
                            </button>
                          </div>
                        </td>
                      </tr>
                    ))}
                    {!investment.movements.length && (
                      <tr><td colSpan="5">Nenhuma movimentação registrada.</td></tr>
                    )}
                  </tbody>
                </table>
              </div>
            </article>
          ))}
        </section>
      </section>

      {modal && (
        <div className="dialog-backdrop" onMouseDown={(event) => {
          if (event.target === event.currentTarget && !pending) setModal(null);
        }}>
          <section className="configuration-dialog" role="dialog" aria-modal="true"
            aria-labelledby="investment-dialog-title">
            <div className="dialog-heading">
              <div>
                <h2 id="investment-dialog-title">
                  {modal.kind === "investment" ? "Novo investimento" :
                    modal.kind === "movement" ? "Registrar movimentação" : "Editar movimentação"}
                </h2>
                {modal.investment && <p>{modal.investment.description}</p>}
              </div>
              <button className="icon-button" type="button" aria-label="Fechar"
                disabled={pending} onClick={() => setModal(null)}>×</button>
            </div>
            {error && <p className="form-message error" role="alert">{error}</p>}
            <form className="configuration-form" onSubmit={save}>
              {modal.kind === "investment" ? (
                <>
                  <div className="field">
                    <label htmlFor="investment-description">Descrição</label>
                    <input id="investment-description" maxLength="160" required value={form.description}
                      onChange={(event) => change("description", event.target.value)} />
                  </div>
                  <div className="field">
                    <label htmlFor="investment-type">Tipo</label>
                    <select id="investment-type" required value={form.type_id}
                      onChange={(event) => change("type_id", event.target.value)}>
                      {types.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
                    </select>
                  </div>
                  <div className="field">
                    <label htmlFor="investment-institution">Instituição</label>
                    <select id="investment-institution" required value={form.institution_id}
                      onChange={(event) => change("institution_id", event.target.value)}>
                      {institutions.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
                    </select>
                  </div>
                  <MoneyField
                    id="investment-opening-balance"
                    label="Saldo inicial (R$ · opcional)"
                    onChange={(value) => change("opening_balance", value)}
                    value={form.opening_balance}
                  />
                </>
              ) : (
                <>
                  <div className="field">
                    <label htmlFor="investment-movement-type">Movimentação</label>
                    <select id="investment-movement-type" required disabled={modal.kind === "edit-movement"}
                      value={form.movement_type} onChange={(event) => change("movement_type", event.target.value)}>
                      <option value="deposit">Aporte</option>
                      <option value="withdrawal">Resgate</option>
                      <option value="earnings">Rendimento</option>
                    </select>
                  </div>
                  <div className="field">
                    <label htmlFor="investment-movement-date">Data</label>
                    <DateField id="investment-movement-date" required value={form.movement_date}
                      onChange={(value) => change("movement_date", value)} />
                  </div>
                  <MoneyField
                    id="investment-movement-amount"
                    label="Valor (R$)"
                    onChange={(value) => change("amount", value)}
                    required
                    value={form.amount}
                  />
                  {usesAccount && (
                    <div className="field">
                      <label htmlFor="investment-movement-account">
                        {form.movement_type === "deposit" ? "Conta de saída" : "Conta de entrada"}
                      </label>
                      <select id="investment-movement-account" required value={form.account_id}
                        onChange={(event) => change("account_id", event.target.value)}>
                        <option value="">Selecione</option>
                        {accounts.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
                      </select>
                    </div>
                  )}
                  <div className="field">
                    <label htmlFor="investment-movement-notes">Observações (opcional)</label>
                    <input id="investment-movement-notes" maxLength="1000" value={form.notes}
                      onChange={(event) => change("notes", event.target.value)} />
                  </div>
                </>
              )}
              <div className="configuration-dialog-actions">
                <button className="button button-secondary" disabled={pending} onClick={() => setModal(null)} type="button">Cancelar</button>
                <button className="button button-primary" disabled={pending} type="submit">Salvar</button>
              </div>
            </form>
          </section>
        </div>
      )}
    </main>
  );
}
