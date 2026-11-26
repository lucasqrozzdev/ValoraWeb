import { useEffect, useState } from "react";
import {
  configurationApi,
  ensureActiveConfigurationItem,
} from "../configuration/api";
import AppNavigation from "../navigation/AppNavigation";
import { formatDate } from "../configuration/formatting";
import MoneyField, {
  converterParaCentavos,
  formatarCentavos,
} from "../money/MoneyField";
import { cardsApi } from "./api";
import { formatPercentageTenths } from "./formatting";

const EMPTY_FORM = {
  name: "",
  institution_id: "",
  credit_limit: "",
  closing_day: "",
  due_day: "",
  closing_day_policy: "after_close",
  over_limit_policy: "confirm",
};

const EMPTY_PURCHASE_FORM = {
  description: "",
  purchase_date: "",
  total_amount: "",
  installment_count: "1",
  category_id: "",
  subcategory_id: "",
  notes: "",
};

function invoiceStatusLabel(status) {
  return {
    open: "Aberta",
    closed: "Fechada",
    overdue: "Atrasada",
    paid: "Paga",
  }[status] ?? status;
}

function invoiceMonthLabel(competence) {
  const [year, month] = competence.split("-").map(Number);
  const monthLabel = new Intl.DateTimeFormat("pt-BR", {
    month: "short",
    timeZone: "UTC",
  }).format(new Date(Date.UTC(year, month - 1, 1))).replace(".", "");
  return `${monthLabel} ${String(year).slice(-2)}`;
}

export function InvoicePaymentHistory({ payments }) {
  return (
    <section className="invoice-payment-history">
      <h4>Histórico de pagamentos</h4>
      {!Array.isArray(payments) ? (
        <p className="card-empty-state" role="alert">
          Histórico indisponível. Reinicie o backend e atualize esta página.
        </p>
      ) : payments.length === 0 ? (
        <p className="card-empty-state">Nenhum pagamento registrado para esta fatura.</p>
      ) : payments.map((payment) => (
        <article className="invoice-payment-entry" key={payment.id}>
          <div>
            <strong>{formatDate(payment.payment_date)}</strong>
            <small>
              Conta: {payment.account_name}
              {payment.reversed_at ? " · Pagamento estornado" : " · Confirmado"}
            </small>
          </div>
          <strong>{formatarCentavos(payment.amount_cents)}</strong>
        </article>
      ))}
    </section>
  );
}

export default function CardPage({
  user,
  csrfToken,
  onLogout,
  onOpenSettings,
  onOpenExpenses,
  onOpenIncomes,
  onOpenDashboard,
  onNavigate,
  purchaseTarget,
  onPurchaseTargetHandled,
}) {
  const [cards, setCards] = useState([]);
  const [configuration, setConfiguration] = useState(null);
  const [stageCompetence, setStageCompetence] = useState("");
  const [selectedCardId, setSelectedCardId] = useState("");
  const [activeTab, setActiveTab] = useState("overview");
  const [selectedInvoiceId, setSelectedInvoiceId] = useState("");
  const [invoiceLoading, setInvoiceLoading] = useState(false);
  const [panel, setPanel] = useState(null);
  const [history, setHistory] = useState([]);
  const [purchases, setPurchases] = useState([]);
  const [invoices, setInvoices] = useState([]);
  const [invoiceDetails, setInvoiceDetails] = useState(null);
  const [panelVersion, setPanelVersion] = useState(0);
  const [modal, setModal] = useState(null);
  const [form, setForm] = useState(EMPTY_FORM);
  const [purchaseForm, setPurchaseForm] = useState(EMPTY_PURCHASE_FORM);
  const [invoicePayment, setInvoicePayment] = useState({
    payment_date: "",
    account_id: "",
  });
  const [pending, setPending] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  async function loadCards(preferredId = selectedCardId) {
    const [nextCards, nextConfiguration] = await Promise.all([
      cardsApi.list(),
      configurationApi.get(),
    ]);
    setCards(nextCards);
    setConfiguration(nextConfiguration);
    const selected = nextCards.find(
      (card) => String(card.id) === String(preferredId),
    ) ?? nextCards[0];
    const nextSelectedId = selected ? String(selected.id) : "";
    if (nextSelectedId !== selectedCardId) {
      setSelectedInvoiceId("");
      setInvoiceDetails(null);
      setInvoiceLoading(false);
      setPanel(null);
      setHistory([]);
      setPurchases([]);
      setInvoices([]);
    }
    setSelectedCardId(nextSelectedId);
  }

  useEffect(() => {
    loadCards(purchaseTarget?.cardId ?? "")
      .catch((loadError) => setError(loadError.message))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (!selectedCardId) {
      setPanel(null);
      setHistory([]);
      setPurchases([]);
      setInvoices([]);
      setInvoiceDetails(null);
      setSelectedInvoiceId("");
      setInvoiceLoading(false);
      return undefined;
    }
    let active = true;
    Promise.all([
      cardsApi.panel(selectedCardId, stageCompetence),
      cardsApi.history(selectedCardId),
      cardsApi.purchases(selectedCardId),
      cardsApi.invoices(selectedCardId),
    ])
      .then(([nextPanel, nextHistory, nextPurchases, nextInvoices]) => {
        if (!active) return;
        setPanel(nextPanel);
        setHistory(nextHistory);
        setPurchases(nextPurchases);
        setInvoices(nextInvoices);
      })
      .catch((loadError) => {
        if (active) setError(loadError.message);
      });
    return () => {
      active = false;
    };
  }, [selectedCardId, panelVersion, stageCompetence]);

  useEffect(() => {
    if (activeTab !== "invoices" || !selectedCardId) return undefined;
    if (!selectedInvoiceId) {
      if (!invoices.length) return undefined;
      const currentInvoice = invoices.find(
        (invoice) => String(invoice.id) === String(panel?.current_invoice?.id),
      );
      const defaultInvoice = currentInvoice ?? invoices[0];
      setSelectedInvoiceId(String(defaultInvoice.id));
      return undefined;
    }

    let active = true;
    setInvoiceLoading(true);
    cardsApi.invoice(selectedCardId, selectedInvoiceId)
      .then((details) => {
        if (!active) return;
        if (!details?.invoice || !Array.isArray(details.installments)) {
          throw new Error("Não foi possível carregar os dados desta fatura. Atualize a página e tente novamente.");
        }
        setInvoiceDetails(details);
      })
      .catch((loadError) => {
        if (active) setError(loadError.message);
      })
      .finally(() => {
        if (active) setInvoiceLoading(false);
      });
    return () => {
      active = false;
    };
  }, [
    activeTab,
    selectedCardId,
    selectedInvoiceId,
    invoices,
    panel?.current_invoice?.id,
    panelVersion,
  ]);

  useEffect(() => {
    if (!purchaseTarget || !purchases.length) return;
    const purchaseElement = document.getElementById(
      `card-purchase-${purchaseTarget.purchaseId}`,
    );
    if (purchaseElement) {
      purchaseElement.scrollIntoView({ behavior: "smooth", block: "center" });
      onPurchaseTargetHandled?.();
    }
  }, [purchases, purchaseTarget, onPurchaseTargetHandled]);

  function change(field, value) {
    setForm((current) => ({ ...current, [field]: value }));
  }

  async function openCreate() {
    setError("");
    setMessage("");
    setPending(true);
    try {
      let institution = (configuration?.institutions ?? []).find(
        (item) => item.active,
      );
      if (!institution) {
        institution = await ensureActiveConfigurationItem(
          configuration,
          "institutions",
          "Não informada",
          csrfToken,
        );
        setConfiguration(await configurationApi.get());
      }
      setForm({ ...EMPTY_FORM, institution_id: String(institution.id) });
      setModal({ kind: "create" });
    } catch (openError) {
      setError(openError.message);
    } finally {
      setPending(false);
    }
  }

  function openEdit(card) {
    setForm({
      ...EMPTY_FORM,
      credit_limit: formatarCentavos(card.credit_limit_cents, false),
      closing_day: String(card.closing_day),
      due_day: String(card.due_day),
      closing_day_policy: card.closing_day_policy,
      over_limit_policy: card.over_limit_policy,
    });
    setModal({ kind: "edit", card });
    setError("");
    setMessage("");
  }

  async function save(event) {
    event.preventDefault();
    const creditLimitCents = converterParaCentavos(form.credit_limit);
    const closingDay = Number(form.closing_day);
    const dueDay = Number(form.due_day);
    if (creditLimitCents === null) {
      setError("Informe um limite positivo de até R$ 999.999.999,99.");
      return;
    }
    if (
      !Number.isInteger(closingDay) || closingDay < 1 || closingDay > 31
      || !Number.isInteger(dueDay) || dueDay < 1 || dueDay > 31
    ) {
      setError("Os dias de fechamento e vencimento devem estar entre 1 e 31.");
      return;
    }

    const payload = {
      credit_limit_cents: creditLimitCents,
      closing_day: closingDay,
      due_day: dueDay,
      closing_day_policy: form.closing_day_policy,
      over_limit_policy: form.over_limit_policy,
    };
    if (modal.kind === "create") {
      payload.name = form.name;
      payload.institution_id = Number(form.institution_id);
    }

    setPending(true);
    setError("");
    setMessage("");
    try {
      const saved = modal.kind === "create"
        ? await cardsApi.create(payload, csrfToken)
        : await cardsApi.update(modal.card.id, payload, csrfToken);
      await loadCards(saved.id);
      setPanelVersion((version) => version + 1);
      setModal(null);
      setMessage(modal.kind === "create" ? "Cartão cadastrado." : "Parâmetros atualizados.");
    } catch (saveError) {
      setError(saveError.message);
    } finally {
      setPending(false);
    }
  }

  function changePurchase(field, value) {
    setPurchaseForm((current) => ({ ...current, [field]: value }));
  }

  function openPurchaseCreate() {
    const category = activeExpenseCategories[0];
    setPurchaseForm({
      ...EMPTY_PURCHASE_FORM,
      purchase_date: configuration?.preferences.current_date ?? "",
      category_id: category ? String(category.id) : "",
    });
    setModal({ kind: "purchase-create" });
    setError("");
    setMessage("");
  }

  function openPurchaseEdit(purchase) {
    setPurchaseForm({
      description: purchase.description,
      purchase_date: purchase.purchase_date,
      total_amount: formatarCentavos(purchase.total_amount_cents, false),
      installment_count: String(purchase.installment_count),
      category_id: String(purchase.category_id),
      subcategory_id: purchase.subcategory_id
        ? String(purchase.subcategory_id)
        : "",
      notes: purchase.notes ?? "",
      can_change_schedule: purchase.can_change_schedule,
    });
    setModal({ kind: "purchase-edit", purchase });
    setError("");
    setMessage("");
  }

  async function savePurchase(event) {
    event.preventDefault();
    const canChangeSchedule =
      modal.kind === "purchase-create" || purchaseForm.can_change_schedule;
    const totalAmountCents = canChangeSchedule
      ? converterParaCentavos(purchaseForm.total_amount)
      : null;
    const installmentCount = Number(purchaseForm.installment_count);
    const categoryId = Number(purchaseForm.category_id);
    if (canChangeSchedule && totalAmountCents === null) {
      setError("Informe um valor positivo com até duas casas decimais.");
      return;
    }
    if (canChangeSchedule && (
      !Number.isInteger(installmentCount)
      || installmentCount < 1
      || installmentCount > 48
    )) {
      setError("O número de parcelas deve estar entre 1 e 48.");
      return;
    }
    if (!Number.isInteger(categoryId) || categoryId < 1) {
      setError("Selecione uma categoria de despesa.");
      return;
    }

    const scheduleChanged =
      modal.kind === "purchase-create"
      || (
        canChangeSchedule
        && (
          purchaseForm.purchase_date !== modal.purchase.purchase_date
          || totalAmountCents !== modal.purchase.total_amount_cents
          || installmentCount !== modal.purchase.installment_count
        )
      );
    const payload = {
      description: purchaseForm.description,
      category_id: categoryId,
      subcategory_id: purchaseForm.subcategory_id
        ? Number(purchaseForm.subcategory_id)
        : null,
      notes: purchaseForm.notes.trim() || null,
    };
    if (scheduleChanged) {
      payload.purchase_date = purchaseForm.purchase_date;
      payload.total_amount_cents = totalAmountCents;
      payload.installment_count = installmentCount;
    }
    if (modal.kind === "purchase-create" && totalAmountCents > panel.available_amount_cents) {
      if (selectedCard.over_limit_policy === "reject") {
        setError("A compra excede o limite disponível e foi bloqueada pela política do cartão.");
        return;
      }
      const confirmed = window.confirm(
        `A compra excede o limite disponível de ${formatarCentavos(panel.available_amount_cents)}. Deseja confirmar mesmo assim?`,
      );
      if (!confirmed) return;
      payload.over_limit_confirmed = true;
    }
    setPending(true);
    setError("");
    setMessage("");
    try {
      if (modal.kind === "purchase-create") {
        await cardsApi.createPurchase(
          selectedCardId,
          payload,
          csrfToken,
        );
      } else {
        await cardsApi.updatePurchase(
          selectedCardId,
          modal.purchase.id,
          payload,
          csrfToken,
        );
      }
      await loadCards(selectedCardId);
      setPanelVersion((version) => version + 1);
      setModal(null);
      setMessage(
        modal.kind === "purchase-create"
          ? "Compra registrada e parcelas vinculadas às faturas."
          : "Compra atualizada.",
      );
    } catch (saveError) {
      setError(saveError.message);
    } finally {
      setPending(false);
    }
  }

  async function cancelPurchase(purchase) {
    if (!window.confirm(`Cancelar a compra "${purchase.description}"?`)) {
      return;
    }
    setPending(true);
    setError("");
    setMessage("");
    try {
      await cardsApi.cancelPurchase(
        selectedCardId,
        purchase.id,
        csrfToken,
      );
      await loadCards(selectedCardId);
      setPanelVersion((version) => version + 1);
      setMessage("Compra cancelada; parcelas pagas e histórico foram preservados.");
    } catch (cancelError) {
      setError(cancelError.message);
    } finally {
      setPending(false);
    }
  }

  async function openInvoice(invoice) {
    setActiveTab("invoices");
    setSelectedInvoiceId(String(invoice.id));
    setInvoiceDetails(null);
    setError("");
  }

  function selectCard(cardId) {
    setSelectedCardId(String(cardId));
    setSelectedInvoiceId("");
    setInvoiceDetails(null);
    setInvoiceLoading(false);
    setPanel(null);
    setHistory([]);
    setPurchases([]);
    setInvoices([]);
    setError("");
    setMessage("");
  }

  function openInvoicePayment() {
    const account = (configuration?.accounts ?? []).find((item) => item.active);
    setInvoicePayment({
      payment_date: configuration?.preferences.current_date ?? "",
      account_id: account ? String(account.id) : "",
    });
    setModal({ kind: "invoice-pay", invoice: invoiceDetails.invoice });
    setError("");
    setMessage("");
  }

  async function payInvoice(event) {
    event.preventDefault();
    if (!invoicePayment.account_id) {
      setError("Selecione uma conta ativa para pagar a fatura.");
      return;
    }
    setPending(true);
    setError("");
    setMessage("");
    try {
      const updated = await cardsApi.payInvoice(
        selectedCardId,
        modal.invoice.id,
        {
          payment_date: invoicePayment.payment_date,
          account_id: Number(invoicePayment.account_id),
        },
        csrfToken,
      );
      setInvoiceDetails(updated);
      setModal(null);
      setPanelVersion((version) => version + 1);
      setConfiguration(await configurationApi.get());
      setMessage("Fatura paga; parcelas liquidadas e saldo da conta atualizado.");
    } catch (paymentError) {
      setError(paymentError.message);
    } finally {
      setPending(false);
    }
  }

  async function toggleActive(card) {
    setPending(true);
    setError("");
    setMessage("");
    try {
      await cardsApi.setActive(card.id, !card.active, csrfToken);
      await loadCards(card.id);
      setPanelVersion((version) => version + 1);
      setMessage(card.active ? "Cartão inativado; faturas e histórico foram preservados." : "Cartão reativado.");
    } catch (toggleError) {
      setError(toggleError.message);
    } finally {
      setPending(false);
    }
  }

  const activeInstitutions = (configuration?.institutions ?? []).filter(
    (institution) => institution.active,
  );
  const selectedCard = cards.find(
    (card) => String(card.id) === selectedCardId,
  );
  const activeExpenseCategories = (configuration?.categories ?? []).filter(
    (category) => category.nature === "expense" && category.active,
  );
  const orderedInvoices = [...invoices].sort((first, second) =>
    first.competence.localeCompare(second.competence),
  );
  const selectedInvoiceIndex = orderedInvoices.findIndex(
    (invoice) => String(invoice.id) === selectedInvoiceId,
  );
  const selectedInvoice = invoiceDetails?.invoice;
  const invoiceInstallments = Array.isArray(invoiceDetails?.installments)
    ? invoiceDetails.installments
    : [];
  const invoicePayments = Array.isArray(invoiceDetails?.payments)
    ? invoiceDetails.payments
    : null;
  const activeInvoice = selectedInvoice ?? orderedInvoices.find(
    (invoice) => String(invoice.id) === selectedInvoiceId,
  );
  const invoicePaidAmount = selectedInvoice
    ? selectedInvoice.paid_amount_cents
    : activeInvoice?.status === "paid" ? activeInvoice.total_amount_cents : 0;
  const invoiceRemainingAmount = activeInvoice
    ? Math.max(0, activeInvoice.total_amount_cents - invoicePaidAmount)
    : 0;
  const maximumInvoiceAmount = Math.max(
    0,
    ...orderedInvoices.map((invoice) => invoice.total_amount_cents),
  );
  const purchaseSubcategories = (configuration?.subcategories ?? []).filter(
    (subcategory) =>
      subcategory.active
      && String(subcategory.category_id) === purchaseForm.category_id,
  );

  return (
    <main className="configuration-page">
      <AppNavigation
        activePage="cards"
        onLogout={onLogout}
        onNavigate={onNavigate}
        user={user}
      />

      <section className="configuration-content">
        <div className="configuration-heading income-heading cards-page-heading">
          <div>
            <p className="cards-page-eyebrow">CONTROLE DE CRÉDITO</p>
            <h1>Cartões de crédito</h1>
            <p>Gerencie limites, faturas e compras dos seus cartões.</p>
          </div>
          <button
            className="button button-primary"
            disabled={pending || !configuration}
            onClick={openCreate}
            type="button"
          >
            + Novo cartão
          </button>
        </div>
        {message && <p className="form-message success" role="status">{message}</p>}
        {error && <p className="form-message error" role="alert">{error}</p>}
        {!activeInstitutions.length && (
          <p className="configuration-notice" role="status">
            Se não houver instituição cadastrada, será usada “Não informada”.
          </p>
        )}

        <div className="card-layout">
          <aside className="card-list" aria-label="Cartões cadastrados">
            <div className="card-list-heading">
              <h2>Seus cartões</h2>
              <span>{cards.length}</span>
            </div>
            {loading && <p role="status">Carregando cartões...</p>}
            {!loading && cards.length === 0 && (
              <p className="card-empty-state">Nenhum cartão cadastrado.</p>
            )}
            {cards.map((card) => (
              <button
                aria-pressed={String(card.id) === selectedCardId}
                className={`card-list-item ${String(card.id) === selectedCardId ? "selected" : ""}`}
                key={card.id}
                onClick={() => selectCard(card.id)}
                type="button"
              >
                <span aria-hidden="true" className="card-list-mark" />
                <span className="card-list-copy">
                  <span>{card.name}</span>
                  <small>{card.institution}</small>
                </span>
                <span className={`card-list-status ${card.active ? "active" : "inactive"}`}>
                  {card.active ? "Ativo" : "Inativo"}
                </span>
              </button>
            ))}
          </aside>

          {selectedCard && panel && (
            <section className="card-dashboard" aria-label={`Painel do cartão ${selectedCard.name}`}>
              <div className="card-dashboard-heading">
                <div>
                  <h2>{activeTab === "invoices" ? "Faturas do Cartão" : "Resumo do cartão"}</h2>
                  <p>
                    {activeTab === "invoices"
                      ? `${selectedCard.name} · ${selectedCard.institution}`
                      : "Acompanhe o limite disponível e o uso do crédito."}
                  </p>
                </div>
                <div className="card-dashboard-actions">
                  <button className="button button-secondary" disabled={pending} onClick={() => openEdit(selectedCard)} type="button">
                    Editar parâmetros
                  </button>
                  <button className="button button-secondary" disabled={pending} onClick={() => toggleActive(selectedCard)} type="button">
                    {selectedCard.active ? "Inativar" : "Reativar"}
                  </button>
                </div>
              </div>

              <div aria-label="Seções do cartão" className="card-tabs" role="tablist">
                <button
                  aria-controls="card-overview-panel"
                  aria-selected={activeTab === "overview"}
                  className={activeTab === "overview" ? "active" : ""}
                  id="card-overview-tab"
                  onClick={() => setActiveTab("overview")}
                  role="tab"
                  type="button"
                >
                  Visão geral
                </button>
                <button
                  aria-controls="card-invoices-panel"
                  aria-selected={activeTab === "invoices"}
                  className={activeTab === "invoices" ? "active" : ""}
                  id="card-invoices-tab"
                  onClick={() => setActiveTab("invoices")}
                  role="tab"
                  type="button"
                >
                  Faturas do Cartão
                </button>
              </div>

              {activeTab === "overview" && (
              <div
                aria-labelledby="card-overview-tab"
                className="card-tab-panel"
                id="card-overview-panel"
                role="tabpanel"
              >
              <section className="card-overview" aria-label={`Limite e utilização de ${selectedCard.name}`}>
                <div className="card-overview-top">
                  <span className="card-overview-brand">
                    <span aria-hidden="true" className="card-overview-mark" />
                    Valora <span>·</span> crédito
                  </span>
                  <span className={`card-overview-status ${selectedCard.active ? "active" : "inactive"}`}>
                    {selectedCard.active ? "Ativo" : "Inativo"}
                  </span>
                </div>
                <div className="card-overview-main">
                  <div className="card-overview-identity">
                    <span>{selectedCard.institution}</span>
                    <h3>{selectedCard.name}</h3>
                    <small>Limite total</small>
                    <strong>{formatarCentavos(panel.card.credit_limit_cents)}</strong>
                  </div>
                  <div className="card-overview-available">
                    <span>Disponível para usar</span>
                    <strong>{formatarCentavos(panel.available_amount_cents)}</strong>
                  </div>
                </div>
                <div className="card-overview-footer">
                  <div
                    className="card-overview-track"
                    role="progressbar"
                    aria-label="Percentual do limite utilizado"
                    aria-valuemin="0"
                    aria-valuemax="100"
                    aria-valuenow={Math.min(100, panel.utilization_tenths_percent / 10)}
                  >
                    <span style={{ width: `${Math.min(100, panel.utilization_tenths_percent / 10)}%` }} />
                  </div>
                  <span>
                    {formatPercentageTenths(panel.utilization_tenths_percent)} utilizado
                  </span>
                </div>
              </section>

              <div className="card-metrics">
                <article>
                  <span>Limite utilizado</span>
                  <strong>{formatarCentavos(panel.used_amount_cents)}</strong>
                </article>
                <article>
                  <span>Limite disponível</span>
                  <strong>{formatarCentavos(panel.available_amount_cents)}</strong>
                </article>
                <article>
                  <span>Utilização</span>
                  <strong>{formatPercentageTenths(panel.utilization_tenths_percent)}</strong>
                </article>
              </div>

              <div className="card-dashboard-heading">
                <h3>Estágios das compras</h3>
                <div className="field">
                  <label htmlFor="card-stage-competence">Competência (vazio = todo período)</label>
                  <input
                    id="card-stage-competence"
                    onChange={(event) => setStageCompetence(event.target.value)}
                    type="month"
                    value={stageCompetence}
                  />
                </div>
              </div>
              <div className="card-metrics">
                <article>
                  <span>Total lançado</span>
                  <strong>{formatarCentavos(panel.launched_amount_cents)}</strong>
                </article>
                <article>
                  <span>Faturado</span>
                  <strong>{formatarCentavos(panel.billed_amount_cents)}</strong>
                </article>
                <article>
                  <span>Pendente de pagamento</span>
                  <strong>{formatarCentavos(panel.pending_amount_cents)}</strong>
                </article>
                <article>
                  <span>A cobrar</span>
                  <strong>{formatarCentavos(panel.to_charge_amount_cents)}</strong>
                </article>
              </div>

              <div className="card-cycle-dates">
                <p><span>Próximo fechamento</span><strong>{formatDate(panel.next_closing_date)}</strong></p>
                <p><span>Próximo vencimento</span><strong>{formatDate(panel.next_due_date)}</strong></p>
              </div>

              <section className="card-history">
                <div className="card-dashboard-heading">
                  <h3>Compras registradas</h3>
                  <button
                    className="button button-primary"
                    disabled={pending || !selectedCard.active || !activeExpenseCategories.length}
                    onClick={openPurchaseCreate}
                    type="button"
                  >
                    + Nova compra
                  </button>
                </div>
                {!activeExpenseCategories.length && (
                  <p className="card-empty-state">
                    Cadastre uma categoria de despesa ativa para registrar compras.
                  </p>
                )}
                {purchases.length === 0 ? (
                  <p className="card-empty-state">Nenhuma compra registrada.</p>
                ) : purchases.map((purchase) => (
                  <article
                    className="card-history-entry"
                    id={`card-purchase-${purchase.id}`}
                    key={purchase.id}
                  >
                    <div>
                      <span>
                        {formatDate(purchase.purchase_date)} · {purchase.category_name}
                        {purchase.cancelled_at ? " · Cancelada" : ""}
                      </span>
                      <strong>{purchase.description} · {formatarCentavos(purchase.total_amount_cents)}</strong>
                      <small>
                        {purchase.installment_count} {purchase.installment_count === 1 ? "parcela" : "parcelas"} ·{" "}
                        {purchase.paid_installment_count} pagas ·{" "}
                        {purchase.unpaid_installment_count} pendentes
                      </small>
                      {purchase.installments.map((installment) => (
                        <small key={installment.id}>
                          {installment.installment_number}/{purchase.installment_count} ·{" "}
                          {formatarCentavos(installment.amount_cents)} · fatura{" "}
                          {installment.competence} ·{" "}
                          {installment.status === "paid" ? "Paga" : "Não paga"}
                        </small>
                      ))}
                    </div>
                    {!purchase.cancelled_at && (
                      <div className="card-dashboard-actions">
                        <button
                          className="button button-secondary"
                          disabled={pending}
                          onClick={() => openPurchaseEdit(purchase)}
                          type="button"
                        >
                          Editar
                        </button>
                        <button
                          className="button button-secondary"
                          disabled={pending}
                          onClick={() => cancelPurchase(purchase)}
                          type="button"
                        >
                          Cancelar compra
                        </button>
                      </div>
                    )}
                  </article>
                ))}
              </section>
              <section className="card-history">
                <h3>Histórico de parâmetros</h3>
                {history.length === 0 ? (
                  <p className="card-empty-state">Nenhuma alteração registrada.</p>
                ) : history.map((entry) => (
                  <div className="card-history-entry" key={entry.id}>
                    <span>
                      {entry.event_type === "created" ? "Cadastro" : "Alteração"} ·{" "}
                      {formatDate(entry.effective_at.slice(0, 10))}
                    </span>
                    <strong>{formatarCentavos(entry.credit_limit_cents)}</strong>
                    <small>
                      Fechamento dia {entry.closing_day} · vencimento dia {entry.due_day} · compra no fechamento:{" "}
                      {entry.closing_day_policy === "on_close" ? "fatura que fecha" : "fatura seguinte"}
                    </small>
                  </div>
                ))}
              </section>
              </div>
              )}

              {activeTab === "invoices" && (
              <section
                aria-labelledby="card-invoices-tab"
                className="card-invoice-workspace"
                id="card-invoices-panel"
                role="tabpanel"
              >
                <div className="invoice-workspace-heading">
                  <div>
                    <h3>Faturas do Cartão</h3>
                    <p>
                      {selectedCard.name} · {selectedCard.institution}
                      {panel.current_invoice
                        ? ` · Fatura atual ${panel.current_invoice.competence}`
                        : ""}
                    </p>
                  </div>
                  <div className="field invoice-card-select">
                    <label htmlFor="invoice-card-select">Cartão</label>
                    <select
                      id="invoice-card-select"
                      onChange={(event) => selectCard(event.target.value)}
                      value={selectedCardId}
                    >
                      {cards.map((card) => (
                        <option key={card.id} value={card.id}>
                          {card.name} · {card.institution}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>

                {invoices.length === 0 ? (
                  <p className="card-empty-state invoice-empty-state">
                    Nenhuma fatura registrada para este cartão.
                  </p>
                ) : (
                  <div className="invoice-browser">
                    <section
                      aria-label="Valores das faturas por competência"
                      className="invoice-chart"
                    >
                      {orderedInvoices.map((invoice) => {
                        const barHeight = maximumInvoiceAmount
                          ? Math.max(4, invoice.total_amount_cents / maximumInvoiceAmount * 100)
                          : 4;
                        const selected = String(invoice.id) === selectedInvoiceId;
                        return (
                          <button
                            aria-label={`Fatura ${invoice.competence}: ${formatarCentavos(invoice.total_amount_cents)}, ${invoiceStatusLabel(invoice.status)}`}
                            aria-pressed={selected}
                            className={`invoice-chart-column${selected ? " selected" : ""}`}
                            key={invoice.id}
                            onClick={() => openInvoice(invoice)}
                            type="button"
                          >
                            <span className="invoice-chart-track">
                              <span style={{ height: `${barHeight}%` }} />
                            </span>
                            <small>{invoiceMonthLabel(invoice.competence)}</small>
                          </button>
                        );
                      })}
                    </section>
                    <aside aria-label="Faturas disponíveis" className="invoice-list">
                      <h4>Períodos</h4>
                      {[...orderedInvoices].reverse().map((invoice) => (
                        <button
                          aria-pressed={String(invoice.id) === selectedInvoiceId}
                          className={`invoice-list-item${String(invoice.id) === selectedInvoiceId ? " selected" : ""}`}
                          key={invoice.id}
                          onClick={() => openInvoice(invoice)}
                          type="button"
                        >
                          <span className="invoice-list-item-heading">
                            <strong>{invoice.competence}</strong>
                            <span className={`invoice-status is-${invoice.status}`}>
                              {invoiceStatusLabel(invoice.status)}
                            </span>
                          </span>
                          <strong className="invoice-list-amount">
                            {formatarCentavos(invoice.total_amount_cents)}
                          </strong>
                          <small>
                            Vence em {formatDate(invoice.due_date)} · {invoice.installment_count} lançamento(s)
                          </small>
                        </button>
                      ))}
                    </aside>

                    <div className="invoice-detail">
                      <div className="invoice-period-navigation">
                        <button
                          className="button button-secondary"
                          disabled={selectedInvoiceIndex <= 0 || invoiceLoading}
                          onClick={() => openInvoice(orderedInvoices[selectedInvoiceIndex - 1])}
                          type="button"
                        >
                          ‹ Anterior
                        </button>
                        <div>
                          <strong>{selectedInvoice?.competence ?? "Carregando fatura…"}</strong>
                          {selectedInvoiceIndex >= 0 && (
                            <span>
                              Fatura {selectedInvoiceIndex + 1} de {orderedInvoices.length}
                            </span>
                          )}
                        </div>
                        <button
                          className="button button-secondary"
                          disabled={
                            selectedInvoiceIndex < 0
                            || selectedInvoiceIndex >= orderedInvoices.length - 1
                            || invoiceLoading
                          }
                          onClick={() => openInvoice(orderedInvoices[selectedInvoiceIndex + 1])}
                          type="button"
                        >
                          Próxima ›
                        </button>
                      </div>

                      {invoiceLoading && (
                        <p className="invoice-loading" role="status">Carregando dados da fatura…</p>
                      )}
                      {activeInvoice && (
                        <div className="invoice-metrics">
                          <article>
                            <span>Valor da fatura</span>
                            <strong>{formatarCentavos(activeInvoice.total_amount_cents)}</strong>
                            <small className={`invoice-status is-${activeInvoice.status}`}>
                              {invoiceStatusLabel(activeInvoice.status)}
                            </small>
                          </article>
                          <article>
                            <span>Valor pago</span>
                            <strong>{formatarCentavos(invoicePaidAmount)}</strong>
                            <small>Pagamentos confirmados</small>
                          </article>
                          <article>
                            <span>Valor restante</span>
                            <strong>{formatarCentavos(invoiceRemainingAmount)}</strong>
                            <small>Saldo desta fatura</small>
                          </article>
                          <article>
                            <span>Limite disponível</span>
                            <strong>{formatarCentavos(panel.available_amount_cents)}</strong>
                            <small>Disponível no cartão</small>
                          </article>
                          <article>
                            <span>Data de vencimento</span>
                            <strong>{formatDate(activeInvoice.due_date)}</strong>
                            <small>Fechamento {formatDate(activeInvoice.closing_date)}</small>
                          </article>
                        </div>
                      )}

                      {invoiceDetails && (
                        <>
                          <div className="invoice-detail-heading">
                            <div>
                              <h4>Lançamentos da fatura</h4>
                              <p>{invoiceInstallments.length} compra(s) vinculada(s)</p>
                            </div>
                            {invoiceDetails.invoice.status !== "paid"
                              && invoiceDetails.invoice.status !== "open"
                              && invoiceDetails.invoice.total_amount_cents > 0 && (
                                <button
                                  className="button button-primary"
                                  disabled={pending || !(configuration?.accounts ?? []).some((account) => account.active)}
                                  onClick={openInvoicePayment}
                                  type="button"
                                >
                                  Pagar fatura integral
                                </button>
                              )}
                          </div>
                          <div className="invoice-table-wrap">
                            <table className="invoice-table">
                              <thead>
                                <tr>
                                  <th>Descrição da compra</th>
                                  <th>Categoria</th>
                                  <th>Data</th>
                                  <th>Parcela</th>
                                  <th>Valor</th>
                                  <th>Situação</th>
                                </tr>
                              </thead>
                              <tbody>
                                {invoiceInstallments.map((installment) => (
                                  <tr key={installment.id}>
                                    <td>{installment.purchase_description}</td>
                                    <td>{installment.category_name}</td>
                                    <td>{formatDate(installment.purchase_date)}</td>
                                    <td>
                                      {installment.installment_number}/
                                      {installment.installment_count}
                                    </td>
                                    <td>{formatarCentavos(installment.amount_cents)}</td>
                                    <td>
                                      <span className={`invoice-status ${installment.status === "paid"
                                        ? "is-paid" : "is-pending"}`}>
                                        {installment.status === "paid" ? "Paga" : "Pendente"}
                                      </span>
                                    </td>
                                  </tr>
                                ))}
                                {invoiceInstallments.length === 0 && (
                                  <tr>
                                    <td colSpan="6">Esta fatura não possui lançamentos ativos.</td>
                                  </tr>
                                )}
                              </tbody>
                            </table>
                          </div>

                          <InvoicePaymentHistory payments={invoicePayments} />
                        </>
                      )}
                    </div>
                  </div>
                )}
              </section>
              )}
            </section>
          )}
        </div>
      </section>

      {modal && (
        <div className="dialog-backdrop" role="presentation">
          <section aria-labelledby="card-form-title" aria-modal="true" className="configuration-dialog" role="dialog">
            <div className="dialog-heading">
              <h2 id="card-form-title">
                {modal.kind === "create"
                  ? "Novo cartão"
                  : modal.kind === "edit"
                    ? "Editar parâmetros"
                    : modal.kind === "invoice-pay"
                      ? "Pagar fatura"
                    : modal.kind === "purchase-create"
                      ? "Nova compra"
                      : "Editar compra"}
              </h2>
              <button aria-label="Fechar" className="dialog-close" onClick={() => setModal(null)} type="button">×</button>
            </div>
            <form
              className="configuration-form"
              onSubmit={modal.kind === "invoice-pay"
                ? payInvoice
                : modal.kind.startsWith("purchase-") ? savePurchase : save}
            >
              {modal.kind === "invoice-pay" ? (
                <>
                  <p>
                    O pagamento de {formatarCentavos(modal.invoice.total_amount_cents)} liquidará
                    as parcelas existentes, sem criar uma nova despesa.
                  </p>
                  <div className="field">
                    <label htmlFor="invoice-payment-date">Data do pagamento</label>
                    <input
                      id="invoice-payment-date"
                      max={configuration?.preferences.current_date}
                      onChange={(event) => setInvoicePayment({
                        ...invoicePayment,
                        payment_date: event.target.value,
                      })}
                      required
                      type="date"
                      value={invoicePayment.payment_date}
                    />
                  </div>
                  <div className="field">
                    <label htmlFor="invoice-payment-account">Conta de saída</label>
                    <select
                      id="invoice-payment-account"
                      onChange={(event) => setInvoicePayment({
                        ...invoicePayment,
                        account_id: event.target.value,
                      })}
                      required
                      value={invoicePayment.account_id}
                    >
                      <option value="">Selecione</option>
                      {(configuration?.accounts ?? []).filter((account) => account.active).map((account) => (
                        <option key={account.id} value={account.id}>
                          {account.name} · saldo {formatarCentavos(account.current_balance_cents)}
                        </option>
                      ))}
                    </select>
                  </div>
                </>
              ) : modal.kind.startsWith("purchase-") ? (
                <>
                  <div className="field">
                    <label htmlFor="purchase-description">Descrição</label>
                    <input
                      id="purchase-description"
                      maxLength="200"
                      onChange={(event) => changePurchase("description", event.target.value)}
                      required
                      value={purchaseForm.description}
                    />
                  </div>
                  <div className="field">
                    <label htmlFor="purchase-date">Data da compra</label>
                    <input
                      disabled={modal.kind === "purchase-edit" && !purchaseForm.can_change_schedule}
                      id="purchase-date"
                      onChange={(event) => changePurchase("purchase_date", event.target.value)}
                      required
                      type="date"
                      value={purchaseForm.purchase_date}
                    />
                  </div>
                  <MoneyField
                    disabled={modal.kind === "purchase-edit" && !purchaseForm.can_change_schedule}
                    id="purchase-total"
                    label="Valor total (R$)"
                    onChange={(value) => changePurchase("total_amount", value)}
                    required
                    value={purchaseForm.total_amount}
                  />
                  <div className="field">
                    <label htmlFor="purchase-count">Número de parcelas</label>
                    <input
                      disabled={modal.kind === "purchase-edit" && !purchaseForm.can_change_schedule}
                      id="purchase-count"
                      max="48"
                      min="1"
                      onChange={(event) => changePurchase("installment_count", event.target.value)}
                      required
                      type="number"
                      value={purchaseForm.installment_count}
                    />
                    <small>Use 1 para uma compra à vista.</small>
                  </div>
                  <div className="field">
                    <label htmlFor="purchase-category">Categoria</label>
                    <select
                      id="purchase-category"
                      onChange={(event) => {
                        changePurchase("category_id", event.target.value);
                        changePurchase("subcategory_id", "");
                      }}
                      required
                      value={purchaseForm.category_id}
                    >
                      <option value="">Selecione</option>
                      {activeExpenseCategories.map((category) => (
                        <option key={category.id} value={category.id}>{category.name}</option>
                      ))}
                    </select>
                  </div>
                  {purchaseSubcategories.length > 0 && (
                    <div className="field">
                      <label htmlFor="purchase-subcategory">Subcategoria</label>
                      <select
                        id="purchase-subcategory"
                        onChange={(event) => changePurchase("subcategory_id", event.target.value)}
                        value={purchaseForm.subcategory_id}
                      >
                        <option value="">Sem subcategoria</option>
                        {purchaseSubcategories.map((subcategory) => (
                          <option key={subcategory.id} value={subcategory.id}>{subcategory.name}</option>
                        ))}
                      </select>
                    </div>
                  )}
                  <div className="field">
                    <label htmlFor="purchase-notes">Observações</label>
                    <textarea
                      id="purchase-notes"
                      maxLength="1000"
                      onChange={(event) => changePurchase("notes", event.target.value)}
                      value={purchaseForm.notes}
                    />
                  </div>
                  {modal.kind === "purchase-edit" && !purchaseForm.can_change_schedule && (
                    <p className="configuration-notice">
                      Não há parcelas pendentes; valor, data e quantidade de parcelas não podem ser alterados.
                    </p>
                  )}
                </>
              ) : (
                <>
              {modal.kind === "create" && (
                <>
                  <div className="field">
                    <label htmlFor="card-name">Nome do cartão</label>
                    <input id="card-name" maxLength="120" onChange={(event) => change("name", event.target.value)} required value={form.name} />
                  </div>
                  <div className="field">
                    <label htmlFor="card-institution">Instituição financeira</label>
                    <select id="card-institution" onChange={(event) => change("institution_id", event.target.value)} required value={form.institution_id}>
                      <option value="">Selecione</option>
                      {activeInstitutions.map((institution) => (
                        <option key={institution.id} value={institution.id}>{institution.name}</option>
                      ))}
                    </select>
                  </div>
                </>
              )}
              <MoneyField
                id="card-limit"
                label="Limite total (R$)"
                onChange={(value) => change("credit_limit", value)}
                required
                value={form.credit_limit}
              />
              <div className="field">
                <label htmlFor="card-closing-day">Dia de fechamento</label>
                <input id="card-closing-day" max="31" min="1" onChange={(event) => change("closing_day", event.target.value)} required type="number" value={form.closing_day} />
              </div>
              <div className="field">
                <label htmlFor="card-due-day">Dia de vencimento</label>
                <input id="card-due-day" max="31" min="1" onChange={(event) => change("due_day", event.target.value)} required type="number" value={form.due_day} />
              </div>
              <div className="field">
                <label htmlFor="card-closing-policy">Compra no dia do fechamento</label>
                <select
                  id="card-closing-policy"
                  onChange={(event) => change("closing_day_policy", event.target.value)}
                  required
                  value={form.closing_day_policy}
                >
                  <option value="after_close">Fatura seguinte (padrão)</option>
                  <option value="on_close">Fatura que fecha no dia</option>
                </select>
              </div>
              <div className="field">
                <label htmlFor="card-over-limit-policy">Compra acima do limite</label>
                <select
                  id="card-over-limit-policy"
                  onChange={(event) => change("over_limit_policy", event.target.value)}
                  required
                  value={form.over_limit_policy}
                >
                  <option value="confirm">Exigir confirmação (padrão)</option>
                  <option value="reject">Bloquear compra</option>
                </select>
              </div>
                </>
              )}
              {error && <p className="form-message error" role="alert">{error}</p>}
              <div className="configuration-dialog-actions">
                <button className="button button-secondary" onClick={() => setModal(null)} type="button">Cancelar</button>
                <button className="button button-primary" disabled={pending} type="submit">
                  {pending
                    ? "Aguarde..."
                    : modal.kind === "invoice-pay"
                      ? "Confirmar pagamento"
                      : modal.kind.startsWith("purchase-") ? "Salvar compra" : "Salvar"}
                </button>
              </div>
            </form>
          </section>
        </div>
      )}
    </main>
  );
}
