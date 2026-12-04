import { useEffect, useRef, useState } from "react";
import { formatPercentBasisPoints } from "../dashboard/formatting";
import DateField from "../dates/DateField";
import { formatIncomeDate } from "../incomes/formatting";
import MoneyField, {
  converterParaCentavos,
  formatarCentavos,
} from "../money/MoneyField";
import { goalsApi } from "./api";
import AppNavigation from "../navigation/AppNavigation";

const EMPTY_FORM = {
  name: "",
  category: "",
  target_amount: "",
  accumulated_amount: "0,00",
  deadline: "",
  notes: "",
};

function mapGoalToForm(goal) {
  return {
    name: goal.name,
    category: goal.category,
    target_amount: formatarCentavos(goal.target_amount_cents, false),
    accumulated_amount: formatarCentavos(goal.accumulated_amount_cents, false),
    deadline: goal.deadline,
    notes: goal.notes ?? "",
  };
}

export default function GoalsPage({
  csrfToken,
  user,
  onLogout,
  onOpenDashboard,
  onNavigate,
}) {
  const [goals, setGoals] = useState([]);
  const [asOfDate, setAsOfDate] = useState("");
  const [loading, setLoading] = useState(true);
  const [pending, setPending] = useState(false);
  const [form, setForm] = useState(EMPTY_FORM);
  const [editingId, setEditingId] = useState(null);
  const [fieldErrors, setFieldErrors] = useState({});
  const [errorMessage, setErrorMessage] = useState("");
  const [message, setMessage] = useState("");
  const formRef = useRef(null);

  useEffect(() => {
    if (!Object.keys(fieldErrors).length) return;
    requestAnimationFrame(() => {
      formRef.current
        ?.querySelector('[aria-invalid="true"]')
        ?.focus();
    });
  }, [fieldErrors]);

  async function loadGoals() {
    setLoading(true);
    setErrorMessage("");
    try {
      const result = await goalsApi.list();
      setGoals(result.items);
      setAsOfDate(result.as_of_date);
    } catch (error) {
      setErrorMessage(error.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadGoals();
  }, []);

  function change(field, value) {
    setForm((current) => ({ ...current, [field]: value }));
    setFieldErrors((current) => ({ ...current, [field]: "" }));
    setErrorMessage("");
    setMessage("");
  }

  function resetForm() {
    setForm(EMPTY_FORM);
    setEditingId(null);
    setFieldErrors({});
  }

  function editGoal(goal) {
    setEditingId(goal.id);
    setForm(mapGoalToForm(goal));
    setFieldErrors({});
    setMessage("");
    setErrorMessage("");
    formRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
    formRef.current?.querySelector("#goal-name")?.focus();
  }

  async function submit(event) {
    event.preventDefault();
    setFieldErrors({});
    setErrorMessage("");
    setMessage("");

    const target = converterParaCentavos(form.target_amount);
    const accumulated = converterParaCentavos(form.accumulated_amount);
    const errors = {};
    if (!form.name.trim() || form.name.trim().length > 100) {
      errors.name = "Informe um nome com até 100 caracteres.";
    }
    if (!form.category.trim() || form.category.trim().length > 80) {
      errors.category = "Informe uma categoria com até 80 caracteres.";
    }
    if (target === null || target < 1) {
      errors.target_amount = "Informe um valor maior que zero e até R$ 999.999.999,99.";
    }
    if (accumulated === null) {
      errors.accumulated_amount = "Informe um valor não negativo e até R$ 999.999.999,99.";
    }
    if (!form.deadline) {
      errors.deadline = "Informe a data limite.";
    }
    if (form.notes.length > 1000) {
      errors.notes = "As observações devem ter até 1.000 caracteres.";
    }
    if (Object.keys(errors).length) {
      setFieldErrors(errors);
      return;
    }

    const payload = {
      name: form.name.trim(),
      category: form.category.trim(),
      target_amount_cents: target,
      accumulated_amount_cents: accumulated,
      deadline: form.deadline,
      notes: form.notes.trim() || null,
    };
    setPending(true);
    try {
      if (editingId === null) {
        await goalsApi.create(payload, csrfToken);
        setMessage("Meta cadastrada.");
      } else {
        await goalsApi.update(editingId, payload, csrfToken);
        setMessage("Meta atualizada.");
      }
      resetForm();
      await loadGoals();
    } catch (error) {
      setErrorMessage(error.message);
    } finally {
      setPending(false);
    }
  }

  async function deleteGoal(goal) {
    const confirmed = window.confirm(
      `Excluir a meta “${goal.name}”? Ela será removida da lista; o registro de auditoria será preservado.`,
    );
    if (!confirmed) return;

    setPending(true);
    setErrorMessage("");
    setMessage("");
    try {
      await goalsApi.delete(goal.id, csrfToken);
      setMessage("Meta excluída.");
      if (editingId === goal.id) resetForm();
      await loadGoals();
    } catch (error) {
      setErrorMessage(error.message);
    } finally {
      setPending(false);
    }
  }

  return (
    <main className="configuration-page">
      <AppNavigation
        activePage="goals"
        onLogout={onLogout}
        onNavigate={onNavigate}
        user={user}
      />

      <section className="configuration-content">
        <div className="configuration-heading">
          <div>
            <h1>Metas financeiras</h1>
            <p>
              Acompanhe valores desejados, prazos e aportes mensais necessários.
              {asOfDate && ` Indicadores atualizados em ${formatIncomeDate(asOfDate)}.`}
            </p>
          </div>
        </div>

        {message && <p className="form-message success" role="status">{message}</p>}
        {errorMessage && <p className="form-message error" role="alert">{errorMessage}</p>}

        <section className="configuration-section">
          <div className="configuration-section-heading">
            <div>
              <h2>{editingId === null ? "Cadastrar meta" : "Editar meta"}</h2>
              <p>O acumulado é informado manualmente e não altera contas ou investimentos.</p>
            </div>
          </div>
          <form
            className="goal-form-grid"
            noValidate
            onSubmit={submit}
            ref={formRef}
          >
            <div className="field">
              <label htmlFor="goal-name">Nome *</label>
              <input
                aria-invalid={Boolean(fieldErrors.name)}
                aria-describedby={fieldErrors.name ? "goal-name-error" : undefined}
                id="goal-name"
                maxLength={100}
                onChange={(event) => change("name", event.target.value)}
                required
                value={form.name}
              />
              {fieldErrors.name && <span className="field-error" id="goal-name-error">{fieldErrors.name}</span>}
            </div>
            <div className="field">
              <label htmlFor="goal-category">Categoria *</label>
              <input
                aria-invalid={Boolean(fieldErrors.category)}
                aria-describedby={fieldErrors.category ? "goal-category-error" : undefined}
                id="goal-category"
                maxLength={80}
                onChange={(event) => change("category", event.target.value)}
                required
                value={form.category}
              />
              {fieldErrors.category && <span className="field-error" id="goal-category-error">{fieldErrors.category}</span>}
            </div>
            <MoneyField
              error={fieldErrors.target_amount}
              id="goal-target"
              label="Valor desejado (R$) *"
              onChange={(value) => change("target_amount", value)}
              required
              value={form.target_amount}
            />
            <MoneyField
              error={fieldErrors.accumulated_amount}
              id="goal-accumulated"
              label="Valor já acumulado (R$) *"
              onChange={(value) => change("accumulated_amount", value)}
              required
              value={form.accumulated_amount}
            />
            <div className="field">
              <label htmlFor="goal-deadline">Data limite *</label>
              <DateField
                aria-invalid={Boolean(fieldErrors.deadline)}
                aria-describedby={fieldErrors.deadline ? "goal-deadline-error" : undefined}
                id="goal-deadline"
                onChange={(value) => change("deadline", value)}
                required
                value={form.deadline}
              />
              {fieldErrors.deadline && <span className="field-error" id="goal-deadline-error">{fieldErrors.deadline}</span>}
            </div>
            <div className="field goal-notes">
              <label htmlFor="goal-notes">Observações</label>
              <textarea
                aria-invalid={Boolean(fieldErrors.notes)}
                aria-describedby={fieldErrors.notes ? "goal-notes-error" : undefined}
                id="goal-notes"
                maxLength={1000}
                onChange={(event) => change("notes", event.target.value)}
                rows={3}
                value={form.notes}
              />
              {fieldErrors.notes && <span className="field-error" id="goal-notes-error">{fieldErrors.notes}</span>}
            </div>
            <div className="goal-form-actions">
              <button
                className="button button-primary"
                disabled={pending}
                type="submit"
              >
                {pending ? "Salvando..." : editingId === null ? "Cadastrar meta" : "Salvar alterações"}
              </button>
              {editingId !== null && (
                <button
                  className="button button-secondary"
                  disabled={pending}
                  onClick={resetForm}
                  type="button"
                >
                  Cancelar edição
                </button>
              )}
            </div>
          </form>
        </section>

        <section className="configuration-section" aria-labelledby="goal-list-title">
          <div className="configuration-section-heading">
            <div>
              <h2 id="goal-list-title">Suas metas</h2>
              <p>Restante, progresso e aporte mensal são recalculados a cada alteração.</p>
            </div>
            <button
              className="button button-secondary"
              disabled={loading || pending}
              onClick={loadGoals}
              type="button"
            >
              Atualizar lista
            </button>
          </div>
          {loading && <p role="status">Carregando metas...</p>}
          {!loading && goals.length === 0 && (
            <p className="configuration-empty">Nenhuma meta ativa cadastrada.</p>
          )}
          {!loading && goals.length > 0 && (
            <div className="configuration-table-wrap">
              <table className="configuration-table">
                <thead>
                  <tr>
                    <th scope="col">Meta</th>
                    <th scope="col">Valor desejado</th>
                    <th scope="col">Acumulado</th>
                    <th scope="col">Restante</th>
                    <th scope="col">Progresso</th>
                    <th scope="col">Meses restantes</th>
                    <th scope="col">Aporte mensal</th>
                    <th scope="col">Prazo / situação</th>
                    <th scope="col">Ações</th>
                  </tr>
                </thead>
                <tbody>
                  {goals.map((goal) => (
                    <tr key={goal.id}>
                      <th scope="row">
                        {goal.name}
                        <small className="goal-category">{goal.category}</small>
                        {goal.notes && <small className="goal-category">{goal.notes}</small>}
                      </th>
                      <td>{formatarCentavos(goal.target_amount_cents)}</td>
                      <td>{formatarCentavos(goal.accumulated_amount_cents)}</td>
                      <td>{formatarCentavos(goal.remaining_cents)}</td>
                      <td className="goal-progress-cell">
                        <progress
                          aria-label={`Progresso de ${goal.name}`}
                          max="10000"
                          value={goal.progress_basis_points}
                        />
                        <small>{formatPercentBasisPoints(goal.progress_basis_points)}</small>
                      </td>
                      <td>
                        {goal.months_remaining}
                        {goal.months_remaining === 1 ? " mês" : " meses"}
                      </td>
                      <td>{formatarCentavos(goal.monthly_contribution_cents)}</td>
                      <td>
                        {formatIncomeDate(goal.deadline)}
                        <span className={`goal-status ${goal.status}`}>
                          {goal.status_label}
                        </span>
                      </td>
                      <td>
                        <div className="goal-row-actions">
                          <button
                            className="button button-secondary"
                            disabled={pending}
                            onClick={() => editGoal(goal)}
                            type="button"
                          >
                            Editar
                          </button>
                          <button
                            className="button button-secondary"
                            disabled={pending}
                            onClick={() => deleteGoal(goal)}
                            type="button"
                          >
                            Excluir
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </section>
    </main>
  );
}
