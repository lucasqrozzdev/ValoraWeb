import { useEffect, useMemo, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  LabelList,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import AppNavigation from "../navigation/AppNavigation";
import { formatarCentavos } from "../money/MoneyField";
import DateField from "../dates/DateField";
import { dashboardApi } from "./api";
import {
  formatDate,
  formatMonth,
  formatPercentBasisPoints,
} from "./formatting";

const CATEGORY_COLORS = [
  "var(--color-chart-teal)",
  "var(--color-chart-purple)",
  "var(--color-chart-orange)",
  "var(--color-chart-blue)",
  "var(--color-chart-green)",
];

const INCOME_COLORS = [
  "var(--color-success)",
  "var(--color-chart-green)",
  "var(--color-chart-teal)",
  "var(--color-chart-blue)",
  "var(--color-chart-purple)",
];

const EXPENSE_TYPE_COLORS = {
  fixed: "var(--color-chart-teal)",
  installments: "var(--color-chart-purple)",
  variable: "var(--color-chart-orange)",
};

const ITEM_TYPES = {
  expense: "Conta",
  debt_installment: "Parcela de dívida",
  invoice: "Fatura",
};

function currentMonth() {
  const now = new Date();
  return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}`;
}

function formatMonthLabel(value) {
  const label = formatMonth(value);
  return label.charAt(0).toLocaleUpperCase("pt-BR") + label.slice(1);
}

function monthRange(value) {
  if (!/^\d{4}-\d{2}$/.test(value)) return null;
  const [year, month] = value.split("-").map(Number);
  if (month < 1 || month > 12) return null;
  const finalDay = new Date(year, month, 0).getDate();
  return {
    from: `${value}-01`,
    to: `${value}-${String(finalDay).padStart(2, "0")}`,
  };
}

function formatCompactCents(value) {
  return formatarCentavos(value, false);
}

function groupByWeek(dailyActivity = []) {
  const weeks = [];
  for (let index = 0; index < dailyActivity.length; index += 7) {
    const days = dailyActivity.slice(index, index + 7);
    const first = Number(days[0].date.slice(-2));
    const last = Number(days[days.length - 1].date.slice(-2));
    weeks.push({
      label: `${String(first).padStart(2, "0")}–${String(last).padStart(2, "0")}`,
      received_cents: days.reduce((total, day) => total + day.income_cents, 0),
      paid_cents: days.reduce((total, day) => total + day.expense_cents, 0),
    });
  }
  return weeks;
}

function changeMonth(value, offset) {
  const [year, month] = value.split("-").map(Number);
  const next = new Date(year, month - 1 + offset, 1);
  return `${next.getFullYear()}-${String(next.getMonth() + 1).padStart(2, "0")}`;
}

function comparisonFor(summary, key) {
  return summary?.month_comparison?.[key] ?? null;
}

function OverviewIcon({ name }) {
  const paths = {
    balance: (
      <>
        <path d="M3 9h18M5 9v9m4-9v9m6-9v9m4-9v9M3 20h18M12 3 3 7h18l-9-4Z" />
      </>
    ),
    income: (
      <>
        <path d="M12 19V5m-6 6 6-6 6 6" />
        <path d="M5 20h14" />
      </>
    ),
    expense: (
      <>
        <path d="M12 5v14m6-6-6 6-6-6" />
        <path d="M5 4h14" />
      </>
    ),
    invoice: (
      <>
        <path d="M5 4h14v16l-3-2-4 2-4-2-3 2V4Z" />
        <path d="M8 9h8M8 13h5" />
      </>
    ),
  };

  return (
    <svg aria-hidden="true" fill="none" viewBox="0 0 24 24">
      <g
        stroke="currentColor"
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth="1.8"
      >
        {paths[name]}
      </g>
    </svg>
  );
}

function PanelHeading({ title, description, action }) {
  return (
    <div className="dashboard-panel-heading">
      <div>
        <h2>{title}</h2>
        {description && <p>{description}</p>}
      </div>
      {action && <div className="dashboard-panel-actions">{action}</div>}
    </div>
  );
}

function VariationBadge({ value, inverse = false }) {
  if (value === null || value === undefined) {
    return <span className="dashboard-variation neutral">Sem comparativo</span>;
  }
  const direction = value > 0 ? "up" : value < 0 ? "down" : "same";
  const favorable = direction === "same" || (value > 0) !== inverse;
  const arrow = direction === "up" ? "↑" : direction === "down" ? "↓" : "→";
  const description = direction === "up"
    ? "subiu"
    : direction === "down"
      ? "caiu"
      : "não variou";
  return (
    <span
      aria-label={`${description} ${formatPercentBasisPoints(Math.abs(value))} em relação ao mês anterior`}
      className={`dashboard-variation ${favorable ? "positive" : "negative"}`}
    >
      <span aria-hidden="true">{arrow}</span>
      {formatPercentBasisPoints(Math.abs(value))}
    </span>
  );
}

function OverviewCard({ icon, label, value, variation, inverse = false }) {
  return (
    <article className={`dashboard-overview-card dashboard-overview-${icon}`}>
      <div className="dashboard-overview-top">
        <span className="dashboard-icon-circle">
          <OverviewIcon name={icon} />
        </span>
        <VariationBadge inverse={inverse} value={variation} />
      </div>
      <strong>{value}</strong>
      <span className="dashboard-overview-label">{label}</span>
    </article>
  );
}

function BalanceTimeline({ summary }) {
  const entries = [
    { label: "Inicial", value: summary.opening_balance_cents, kind: "initial" },
    { label: "Saldo atual", value: summary.period_balance_cents, kind: "current" },
    {
      label: "Previsto",
      value: summary.projected_period_balance_cents,
      kind: "projected",
    },
  ];
  return (
    <ol className="dashboard-balance-timeline">
      {entries.map((entry) => (
        <li className={`dashboard-balance-entry ${entry.kind}`} key={entry.kind}>
          <span className="dashboard-balance-marker" aria-hidden="true" />
          <span>{entry.label}</span>
          <strong>{formatarCentavos(entry.value)}</strong>
        </li>
      ))}
    </ol>
  );
}

function ChartEmpty({ children = "Sem movimentações para exibir neste período." }) {
  return <p className="dashboard-chart-empty">{children}</p>;
}

function CashActivityChart({ dailyActivity }) {
  const weeklyActivity = useMemo(() => groupByWeek(dailyActivity), [dailyActivity]);
  if (!weeklyActivity.some((week) => week.received_cents || week.paid_cents)) {
    return <ChartEmpty />;
  }
  return (
    <div className="dashboard-chart dashboard-weekly-chart">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart
          accessibilityLayer
          barGap={5}
          data={weeklyActivity}
          margin={{ top: 12, right: 12, bottom: 0, left: 4 }}
        >
          <CartesianGrid stroke="var(--color-border)" strokeDasharray="3 5" vertical={false} />
          <XAxis
            axisLine={false}
            dataKey="label"
            tick={{ fill: "var(--color-muted)", fontSize: 11 }}
            tickLine={false}
          />
          <YAxis
            axisLine={false}
            tick={{ fill: "var(--color-muted)", fontSize: 10 }}
            tickFormatter={formatCompactCents}
            tickLine={false}
            width={56}
          />
          <Tooltip
            formatter={(value, name) => [
              formatarCentavos(Number(value)),
              name === "received_cents" ? "Receitas" : "Despesas",
            ]}
            labelFormatter={(label) => `Dias ${label}`}
            contentStyle={{
              border: "1px solid var(--color-border)",
              borderRadius: "12px",
              boxShadow: "var(--shadow-popover)",
              fontSize: "12px",
            }}
          />
          <Bar
            dataKey="received_cents"
            fill="var(--color-success)"
            name="Receitas"
            radius={[5, 5, 0, 0]}
          />
          <Bar
            dataKey="paid_cents"
            fill="var(--color-danger)"
            name="Despesas"
            radius={[5, 5, 0, 0]}
          />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

function CategoryRanking({ categories, totalCents, kind }) {
  const isIncome = kind === "income";
  const colors = isIncome ? INCOME_COLORS : CATEGORY_COLORS;
  const label = isIncome ? "receitas" : "despesas";
  if (!categories.length) {
    return <ChartEmpty>{`Sem ${label} para exibir neste período.`}</ChartEmpty>;
  }
  const visibleCategories = categories.slice(0, 6);
  return (
    <>
      <div
        className="dashboard-chart dashboard-category-chart"
        style={{ height: `${Math.min(320, Math.max(190, visibleCategories.length * 38))}px` }}
      >
        <ResponsiveContainer width="100%" height="100%">
          <BarChart
            accessibilityLayer
            data={visibleCategories}
            layout="vertical"
            margin={{ top: 4, right: 26, bottom: 4, left: 2 }}
          >
            <XAxis type="number" hide />
            <YAxis
              axisLine={false}
              dataKey="category_name"
              tick={{ fill: "var(--color-text-secondary)", fontSize: 11 }}
              tickLine={false}
              type="category"
              width={112}
            />
            <Tooltip
              formatter={(value) => [formatarCentavos(Number(value)), "Total"]}
              contentStyle={{
                border: "1px solid var(--color-border)",
                borderRadius: "12px",
                boxShadow: "var(--shadow-popover)",
                fontSize: "12px",
              }}
            />
            <Bar dataKey="amount_cents" radius={[0, 7, 7, 0]}>
              {visibleCategories.map((item, index) => (
                <Cell
                  fill={colors[index % colors.length]}
                  key={item.category_id}
                />
              ))}
              <LabelList
                content={({ x = 0, y = 0, width = 0, height = 0, value }) => {
                  const inside = width >= 55;
                  return (
                    <text
                      fill={inside ? "#ffffff" : "var(--color-text-secondary)"}
                      fontSize="10"
                      fontWeight="700"
                      textAnchor={inside ? "end" : "start"}
                      x={inside ? x + width - 7 : x + width + 6}
                      y={y + height / 2 + 3.5}
                    >
                      {formatPercentBasisPoints(Number(value))}
                    </text>
                  );
                }}
                dataKey="share_basis_points"
              />
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
      {categories.length > visibleCategories.length && (
        <p className="dashboard-panel-footnote">
          Exibindo as 6 categorias com maior valor.
        </p>
      )}
      <p className="dashboard-chart-total">
        Total de {label} no período: <strong>{formatarCentavos(totalCents)}</strong>
      </p>
    </>
  );
}

function CategoryShares({ categories, kind }) {
  const isIncome = kind === "income";
  const label = isIncome ? "receitas" : "despesas";
  const colors = isIncome ? INCOME_COLORS : CATEGORY_COLORS;
  if (!categories.length) {
    return <ChartEmpty>{`Sem ${label} para exibir neste período.`}</ChartEmpty>;
  }
  return (
    <ul className="dashboard-category-shares">
      {categories.slice(0, 5).map((category, index) => (
        <li key={category.category_id}>
          <div className="dashboard-share-label">
            <span>
              <i style={{ backgroundColor: colors[index % colors.length] }} />
              {category.category_name}
            </span>
            <strong>{formatarCentavos(category.amount_cents)}</strong>
          </div>
          <div
            aria-label={`${category.category_name}: ${formatPercentBasisPoints(category.share_basis_points)} das ${label}`}
            className="dashboard-share-track"
            role="img"
          >
            <span
              style={{
                backgroundColor: colors[index % colors.length],
                width: `${Math.min(100, category.share_basis_points / 100)}%`,
              }}
            />
          </div>
        </li>
      ))}
    </ul>
  );
}

function BreakdownDonut({
  items,
  itemKey,
  nameKey = "label",
  colors,
  filterLabel,
  emptyLabel,
  noDataLabel,
}) {
  const [hiddenItems, setHiddenItems] = useState([]);
  const visibleItems = items.filter((item) => !hiddenItems.includes(item[itemKey]));
  const chartItems = visibleItems.filter((item) => item.amount_cents > 0);
  const total = chartItems.reduce((sum, item) => sum + item.amount_cents, 0);
  const hasVisibleValue = chartItems.length > 0;
  const colorsByKey = Array.isArray(colors)
    ? Object.fromEntries(items.map((item, index) => [
      item[itemKey],
      colors[index % colors.length],
    ]))
    : colors;

  function toggleItem(key) {
    setHiddenItems((hidden) => (
      hidden.includes(key)
        ? hidden.filter((item) => item !== key)
        : [...hidden, key]
    ));
  }

  return (
    <>
      <div className="dashboard-donut-wrap">
        {hasVisibleValue ? (
          <ResponsiveContainer width="100%" height="100%">
            <PieChart accessibilityLayer>
              <Pie
                data={chartItems}
                dataKey="amount_cents"
                innerRadius="68%"
                nameKey={nameKey}
                outerRadius="92%"
                paddingAngle={3}
                stroke="var(--color-surface)"
                strokeWidth={3}
              >
                {chartItems.map((item, index) => (
                  <Cell
                    fill={colorsByKey[item[itemKey]] ?? CATEGORY_COLORS[index % CATEGORY_COLORS.length]}
                    key={item[itemKey]}
                  />
                ))}
              </Pie>
              <Tooltip
                formatter={(value) => [formatarCentavos(Number(value)), "Total"]}
                contentStyle={{
                  border: "1px solid var(--color-border)",
                  borderRadius: "12px",
                  boxShadow: "var(--shadow-popover)",
                  fontSize: "12px",
                }}
              />
            </PieChart>
          </ResponsiveContainer>
        ) : (
          <ChartEmpty>{visibleItems.length ? noDataLabel : emptyLabel}</ChartEmpty>
        )}
        {hasVisibleValue && (
          <div className="dashboard-donut-center">
            <span>Total visível</span>
            <strong>{formatarCentavos(total)}</strong>
          </div>
        )}
      </div>
      <div aria-label={filterLabel} className="dashboard-donut-legend">
        {items.map((item, index) => {
          const key = item[itemKey];
          const visible = !hiddenItems.includes(key);
          return (
            <button
              aria-pressed={visible}
              className={!visible ? "is-hidden" : ""}
              key={key}
              onClick={() => toggleItem(key)}
              type="button"
            >
              <i
                style={{
                  backgroundColor: colorsByKey[key] ?? CATEGORY_COLORS[index % CATEGORY_COLORS.length],
                }}
              />
              {item[nameKey]}
            </button>
          );
        })}
      </div>
    </>
  );
}

function CashFlowChart({ dailyActivity }) {
  const hasActivity = dailyActivity.some((day) => day.income_cents || day.expense_cents);
  if (!hasActivity) return <ChartEmpty />;
  return (
    <div className="dashboard-chart dashboard-cash-flow-chart">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart
          accessibilityLayer
          data={dailyActivity}
          margin={{ top: 8, right: 12, bottom: 0, left: 4 }}
        >
          <CartesianGrid stroke="var(--color-border)" strokeDasharray="3 5" vertical={false} />
          <XAxis
            axisLine={false}
            dataKey="day"
            interval="preserveStartEnd"
            tick={{ fill: "var(--color-muted)", fontSize: 10 }}
            tickLine={false}
          />
          <YAxis
            axisLine={false}
            tick={{ fill: "var(--color-muted)", fontSize: 10 }}
            tickFormatter={formatCompactCents}
            tickLine={false}
            width={56}
          />
          <Tooltip
            formatter={(value) => [formatarCentavos(Number(value)), "Fluxo acumulado"]}
            labelFormatter={(day) => `Dia ${day}`}
            contentStyle={{
              border: "1px solid var(--color-border)",
              borderRadius: "12px",
              boxShadow: "var(--shadow-popover)",
              fontSize: "12px",
            }}
          />
          <Line
            activeDot={{ r: 5 }}
            dataKey="cumulative_cents"
            dot={false}
            stroke="var(--color-primary)"
            strokeWidth={2.5}
            type="monotone"
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}

function AccountsTable({ accounts }) {
  const totals = accounts.reduce(
    (result, account) => ({
      received_income_cents: result.received_income_cents + account.received_income_cents,
      paid_expense_cents: result.paid_expense_cents + account.paid_expense_cents,
      current_balance_cents: result.current_balance_cents + account.current_balance_cents,
      projected_balance_cents: result.projected_balance_cents + account.projected_balance_cents,
    }),
    {
      received_income_cents: 0,
      paid_expense_cents: 0,
      current_balance_cents: 0,
      projected_balance_cents: 0,
    },
  );
  if (!accounts.length) {
    return <p className="configuration-empty">Nenhuma conta cadastrada.</p>;
  }
  return (
    <div className="configuration-table-wrap">
      <table className="configuration-table dashboard-accounts-table">
        <thead>
          <tr>
            <th scope="col">Conta</th>
            <th scope="col">Receitas</th>
            <th scope="col">Despesas</th>
            <th scope="col">Saldo</th>
            <th scope="col">Previsto</th>
          </tr>
        </thead>
        <tbody>
          {accounts.map((account) => (
            <tr key={account.id}>
              <th scope="row">{account.name}</th>
              <td>{formatarCentavos(account.received_income_cents)}</td>
              <td>{formatarCentavos(account.paid_expense_cents)}</td>
              <td>{formatarCentavos(account.current_balance_cents)}</td>
              <td>{formatarCentavos(account.projected_balance_cents)}</td>
            </tr>
          ))}
          <tr className="dashboard-total-row">
            <th scope="row">Total</th>
            <td>{formatarCentavos(totals.received_income_cents)}</td>
            <td>{formatarCentavos(totals.paid_expense_cents)}</td>
            <td>{formatarCentavos(totals.current_balance_cents)}</td>
            <td>{formatarCentavos(totals.projected_balance_cents)}</td>
          </tr>
        </tbody>
      </table>
    </div>
  );
}

function UpcomingItems({ items }) {
  const visibleItems = items.slice(0, 8);
  if (!visibleItems.length) {
    return <p className="configuration-empty">Nenhum vencimento em aberto.</p>;
  }
  return (
    <ul className="dashboard-upcoming-list">
      {visibleItems.map((item) => (
        <li className={item.overdue ? "is-overdue" : ""} key={`${item.type}-${item.id}`}>
          <span className="dashboard-upcoming-date">{formatDate(item.due_date)}</span>
          <div className="dashboard-upcoming-copy">
            <strong>{item.description}</strong>
            <span>{ITEM_TYPES[item.type] ?? "Lançamento"}</span>
          </div>
          <div className="dashboard-upcoming-value">
            <strong>{formatarCentavos(item.amount_cents)}</strong>
            <span className={`dashboard-status ${item.overdue ? "overdue" : ""}`}>
              {item.overdue ? "Atrasada" : "A vencer"}
            </span>
          </div>
        </li>
      ))}
    </ul>
  );
}

function PendingSummary({ summary }) {
  const pendingItems = [
    {
      label: "Receitas pendentes",
      count: summary.pending_income_count,
      amount: summary.pending_income_cents,
      kind: "income",
    },
    {
      label: "Despesas a vencer",
      count: summary.pending_expense_count,
      amount: summary.pending_expense_cents,
      kind: "expense",
    },
    {
      label: "Despesas atrasadas",
      count: summary.overdue_expense_count,
      amount: summary.overdue_expense_cents,
      kind: "overdue",
    },
  ];
  return (
    <div aria-label="Resumo de pendências" className="dashboard-pending-summary">
      {pendingItems.map((item) => (
        <div className={`dashboard-pending-item ${item.kind}`} key={item.kind}>
          <span>
            <strong>{item.label}</strong>
            <small>{item.count} {item.count === 1 ? "item" : "itens"}</small>
          </span>
          <strong>{formatarCentavos(item.amount)}</strong>
        </div>
      ))}
    </div>
  );
}

function DebtSummary({ summary, onOpenDebts }) {
  const progress = summary.debt_installments_progress_basis_points;
  return (
    <section className="configuration-section dashboard-panel">
      <PanelHeading
        action={(
          <button className="dashboard-text-action" onClick={onOpenDebts} type="button">
            Ver dívidas
          </button>
        )}
        title="Dívidas"
      />
      <div className="dashboard-debt-stats">
        <div>
          <span>Saldo devedor</span>
          <strong>{formatarCentavos(summary.debt_balance_cents)}</strong>
        </div>
        <div>
          <span>Parcelas restantes</span>
          <strong>{summary.remaining_debt_installment_count}</strong>
        </div>
      </div>
      <div
        aria-label={`Parcelas quitadas: ${formatPercentBasisPoints(progress)}`}
        className="dashboard-progress-track"
        role="img"
      >
        <span style={{ width: `${Math.min(100, (progress ?? 0) / 100)}%` }} />
      </div>
      <p className="dashboard-panel-footnote">
        {progress === null
          ? "Nenhuma parcela cadastrada."
          : `${formatPercentBasisPoints(progress)} das parcelas quitadas`}
      </p>
    </section>
  );
}

function GoalsSummary({ goals = [], onOpenGoals }) {
  const activeGoals = goals.slice(0, 3);
  return (
    <section className="configuration-section dashboard-panel">
      <PanelHeading
        action={(
          <button className="dashboard-text-action" onClick={onOpenGoals} type="button">
            Ver metas
          </button>
        )}
        title="Metas"
      />
      {!activeGoals.length ? (
        <p className="configuration-empty">Nenhuma meta ativa cadastrada.</p>
      ) : (
        <ul className="dashboard-goal-list">
          {activeGoals.map((goal) => (
            <li key={goal.id}>
              <div className="dashboard-goal-heading">
                <strong>{goal.name}</strong>
                <span>{formatPercentBasisPoints(goal.progress_basis_points)}</span>
              </div>
              <div className="dashboard-progress-track">
                <span style={{ width: `${Math.min(100, goal.progress_basis_points / 100)}%` }} />
              </div>
              <small>
                {formatarCentavos(goal.remaining_cents)} restantes
                {" · "}prazo {formatDate(goal.deadline)}
              </small>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

export default function DashboardPage({
  user,
  onLogout,
  onOpenCards,
  onOpenDebts,
  onOpenExpenses,
  onOpenIncomes,
  onOpenInvestments,
  onOpenGoals,
  onOpenSettings,
  onNavigate,
}) {
  const [data, setData] = useState(null);
  const [mode, setMode] = useState("month");
  const [month, setMonth] = useState(currentMonth);
  const [customRange, setCustomRange] = useState(() => {
    const range = monthRange(currentMonth());
    return range ?? { from: "", to: "" };
  });
  const [query, setQuery] = useState(null);
  const [reloadVersion, setReloadVersion] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");
    dashboardApi.get(query ?? {})
      .then((result) => {
        if (!active) return;
        setData(result);
        const resultMonth = result.period.from_date.slice(0, 7);
        setMonth(resultMonth);
        setCustomRange({
          from: result.period.from_date,
          to: result.period.to_date,
        });
      })
      .catch((loadError) => {
        if (active) setError(loadError.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => { active = false; };
  }, [query, reloadVersion]);

  useEffect(() => {
    function reloadWhenFocused() {
      if (!document.hidden) {
        setReloadVersion((version) => version + 1);
      }
    }
    window.addEventListener("focus", reloadWhenFocused);
    return () => window.removeEventListener("focus", reloadWhenFocused);
  }, []);

  function applyPeriod(event) {
    event.preventDefault();
    if (mode === "month") {
      if (!monthRange(month)) {
        setError("Selecione um mês válido.");
        return;
      }
      setQuery({ month });
      return;
    }
    if (!customRange.from || !customRange.to || customRange.from > customRange.to) {
      setError("Informe um intervalo válido, com início anterior ao fim.");
      return;
    }
    setQuery({ from: customRange.from, to: customRange.to });
  }

  function selectMonth(nextMonth) {
    setMonth(nextMonth);
    setMode("month");
    setQuery({ month: nextMonth });
  }

  function retry() {
    setReloadVersion((version) => version + 1);
  }

  const summary = data?.summary;
  const charts = data?.charts;
  const upcoming = data?.upcoming_items ?? [];
  const noTransactions = summary
    && summary.received_income_cents === 0
    && summary.pending_income_cents === 0
    && summary.total_expense_cents === 0;
  const accounts = data?.accounts ?? [];
  const categories = charts?.expenses_by_category ?? [];
  const expenseTypes = charts?.expenses_by_type ?? [];
  const incomeCategories = charts?.incomes_by_category ?? [];
  const incomeOrigins = charts?.incomes_by_origin ?? [];

  return (
    <main className="configuration-page dashboard-page">
      <AppNavigation
        activePage="dashboard"
        onLogout={onLogout}
        onNavigate={onNavigate}
        user={user}
      />

      <section className="configuration-content dashboard-content">
        <div className="dashboard-intro">
          <span aria-hidden="true" className="dashboard-intro-icon">
            <svg fill="none" viewBox="0 0 24 24">
              <path d="M4 19V5m0 14h17" />
              <path d="m7 15 4-4 3 2 6-7" />
              <path d="M16 6h4v4" />
            </svg>
          </span>
          <div>
            <p className="dashboard-eyebrow">PAINEL FINANCEIRO</p>
            <h1>Controle financeiro, com clareza.</h1>
            <p className="dashboard-intro-copy">
              Acompanhe suas receitas, despesas e saldos em cada período.
            </p>
          </div>
        </div>

        <div className="dashboard-month-toolbar">
          <div>
            <span className="dashboard-period-caption">Resumo mensal</span>
            <p aria-live="polite">{formatMonthLabel(month)}</p>
          </div>
          <div aria-label="Selecionar mês do dashboard" className="dashboard-month-switcher">
            <button
              aria-label="Mês anterior"
              disabled={loading}
              onClick={() => selectMonth(changeMonth(month, -1))}
              type="button"
            >
              <span aria-hidden="true">‹</span>
            </button>
            <strong>{formatMonthLabel(month)}</strong>
            <button
              aria-label="Próximo mês"
              disabled={loading}
              onClick={() => selectMonth(changeMonth(month, 1))}
              type="button"
            >
              <span aria-hidden="true">›</span>
            </button>
          </div>
          <details className="dashboard-custom-period">
            <summary>Intervalo personalizado</summary>
            <form className="dashboard-custom-form" onSubmit={applyPeriod}>
              <div className="field">
                <label htmlFor="dashboard-custom-start">Data inicial</label>
                <DateField
                  id="dashboard-custom-start"
                  onChange={(value) => {
                    setMode("custom");
                    setCustomRange({ ...customRange, from: value });
                  }}
                  value={customRange.from}
                />
              </div>
              <div className="field">
                <label htmlFor="dashboard-custom-end">Data final</label>
                <DateField
                  id="dashboard-custom-end"
                  onChange={(value) => {
                    setMode("custom");
                    setCustomRange({ ...customRange, to: value });
                  }}
                  value={customRange.to}
                />
              </div>
              <button className="button button-primary" disabled={loading} type="submit">
                Aplicar
              </button>
            </form>
          </details>
        </div>

        {data && (
          <p className="dashboard-period-label">
            {data.period.label} · saldo atualizado em {formatDate(data.as_of_date)}
          </p>
        )}
        {loading && (
          <p className="dashboard-loading" role="status">Atualizando seu resumo financeiro…</p>
        )}
        {error && (
          <div className="dashboard-error" role="alert">
            <span>{error}</span>
            <button className="dashboard-text-action" onClick={retry} type="button">
              Tentar novamente
            </button>
          </div>
        )}

        {summary && charts && (
          <>
            {noTransactions && (
              <div className="dashboard-empty-month" role="status">
                <strong>Nenhuma movimentação neste mês</strong>
                <span>
                  Os gráficos serão preenchidos quando houver receitas ou despesas no período.
                </span>
              </div>
            )}

            <div className="dashboard-main-grid">
              <div className="dashboard-primary-column">
                <section className="configuration-section dashboard-panel dashboard-balance-panel">
                  <PanelHeading
                    description="Acompanhe o ponto de partida, o saldo realizado e a previsão."
                    title="Saldo do período"
                  />
                  <BalanceTimeline summary={summary} />
                  <div className="dashboard-balance-footnote">
                    <span>Realizado até {formatDate(data.as_of_date)}</span>
                    <span>Valores em reais</span>
                  </div>
                </section>

                <section aria-label="Visão geral financeira" className="dashboard-overview-grid">
                  <OverviewCard
                    icon="balance"
                    label="Saldo nas contas"
                    value={formatarCentavos(summary.period_balance_cents)}
                    variation={comparisonFor(summary, "balance_change_basis_points")}
                  />
                  <OverviewCard
                    icon="income"
                    label="Total recebido"
                    value={formatarCentavos(summary.received_income_cents)}
                    variation={comparisonFor(summary, "received_income_change_basis_points")}
                  />
                  <OverviewCard
                    icon="expense"
                    inverse
                    label="Total gasto"
                    value={formatarCentavos(summary.paid_expense_cents)}
                    variation={comparisonFor(summary, "paid_expense_change_basis_points")}
                  />
                  <OverviewCard
                    icon="invoice"
                    inverse
                    label="Total de faturas"
                    value={formatarCentavos(summary.total_invoice_cents)}
                    variation={comparisonFor(summary, "invoice_total_change_basis_points")}
                  />
                </section>

                <section className="configuration-section dashboard-panel">
                  <PanelHeading
                    description="Valores recebidos e pagos, agrupados por semana."
                    title="Receitas x despesas"
                  />
                  <div className="dashboard-chart-legend">
                    <span><i className="income-legend" /> Receitas</span>
                    <span><i className="expense-legend" /> Despesas</span>
                  </div>
                  <CashActivityChart dailyActivity={charts.daily_activity} />
                </section>

                <section className="configuration-section dashboard-panel">
                  <PanelHeading
                    description="Participação de cada categoria no total das despesas do período."
                    title="Despesas por categoria"
                  />
                  <CategoryRanking
                    categories={categories}
                    kind="expense"
                    totalCents={summary.total_expense_cents}
                  />
                </section>

                <section className="configuration-section dashboard-panel">
                  <PanelHeading
                    description="Participação de cada categoria no total das receitas do período."
                    title="Receitas por categoria"
                  />
                  <CategoryRanking
                    categories={incomeCategories}
                    kind="income"
                    totalCents={summary.total_income_cents}
                  />
                </section>

                <section className="configuration-section dashboard-panel">
                  <PanelHeading
                    description="Valores realizados e previsão por conta."
                    title="Contas"
                  />
                  <AccountsTable accounts={accounts} />
                </section>
              </div>

              <aside aria-label="Mais indicadores financeiros" className="dashboard-side-column">
                <section className="configuration-section dashboard-panel">
                  <PanelHeading
                    description="Participação de cada categoria no total das receitas."
                    title="Receitas por categoria"
                  />
                  <CategoryShares categories={incomeCategories} kind="income" />
                  <p className="dashboard-panel-footnote">
                    Total: {formatarCentavos(summary.total_income_cents)}
                  </p>
                </section>

                <section className="configuration-section dashboard-panel">
                  <PanelHeading
                    description="Receitas agrupadas pelas origens cadastradas."
                    title="Receitas por origem"
                  />
                  <BreakdownDonut
                    colors={INCOME_COLORS}
                    emptyLabel="Nenhuma origem de receita no período."
                    filterLabel="Filtrar receitas por origem"
                    itemKey="origin_id"
                    items={incomeOrigins}
                    nameKey="origin_name"
                    noDataLabel="Sem receitas no período."
                  />
                </section>

                <section className="configuration-section dashboard-panel">
                  <PanelHeading
                    description="Despesas agrupadas pela natureza registrada."
                    title="Tipos de despesa"
                  />
                  <BreakdownDonut
                    colors={EXPENSE_TYPE_COLORS}
                    emptyLabel="Selecione um tipo de despesa."
                    filterLabel="Filtrar despesas por tipo"
                    itemKey="type"
                    items={expenseTypes}
                    noDataLabel="Sem despesas no período."
                  />
                </section>

                <section className="configuration-section dashboard-panel">
                  <PanelHeading
                    description="Participação das categorias no total das despesas."
                    title="Despesas por categoria"
                  />
                  <CategoryShares categories={categories} kind="expense" />
                  <p className="dashboard-panel-footnote">
                    Total: {formatarCentavos(summary.total_expense_cents)}
                  </p>
                </section>

                <section className="configuration-section dashboard-panel">
                  <PanelHeading
                    description="Evolução acumulada das entradas e saídas realizadas."
                    title="Fluxo de caixa"
                  />
                  <CashFlowChart dailyActivity={charts.daily_activity} />
                </section>

                <DebtSummary
                  summary={summary}
                  onOpenDebts={onOpenDebts}
                />

                <section className="configuration-section dashboard-panel">
                  <PanelHeading
                    description="Atrasos aparecem primeiro, seguidos pelos próximos vencimentos."
                    title="Próximos vencimentos"
                  />
                  <PendingSummary summary={summary} />
                  <UpcomingItems items={upcoming} />
                </section>

                <section className="configuration-section dashboard-panel">
                  <PanelHeading
                    action={(
                      <button
                        className="dashboard-text-action"
                        onClick={onOpenInvestments}
                        type="button"
                      >
                        Ver investimentos
                      </button>
                    )}
                    title="Investimentos"
                  />
                  <div className="dashboard-investment-values">
                    <div>
                      <span>Carteira</span>
                      <strong>{formatarCentavos(summary.portfolio_balance_cents)}</strong>
                    </div>
                    <div>
                      <span>Total investido</span>
                      <strong>{formatarCentavos(summary.invested_principal_cents)}</strong>
                    </div>
                  </div>
                </section>

                <GoalsSummary
                  goals={data.goals}
                  onOpenGoals={onOpenGoals}
                />

                <section className="configuration-section dashboard-panel dashboard-other-metrics">
                  <PanelHeading
                    title="Outros indicadores"
                  />
                  <dl>
                    <div>
                      <dt>Resultado realizado</dt>
                      <dd>{formatarCentavos(summary.realized_result_cents)}</dd>
                    </div>
                    <div>
                      <dt>Resultado previsto</dt>
                      <dd>{formatarCentavos(summary.projected_result_cents)}</dd>
                    </div>
                    <div>
                      <dt>Receitas totais</dt>
                      <dd>{formatarCentavos(summary.total_income_cents)}</dd>
                    </div>
                    <div>
                      <dt>Despesas totais</dt>
                      <dd>{formatarCentavos(summary.total_expense_cents)}</dd>
                    </div>
                    <div>
                      <dt>Média mensal de receitas</dt>
                      <dd>{formatarCentavos(summary.average_monthly_income_cents)}</dd>
                    </div>
                    <div>
                      <dt>Média mensal de despesas</dt>
                      <dd>{formatarCentavos(summary.average_monthly_expense_cents)}</dd>
                    </div>
                    <div>
                      <dt>Percentual economizado</dt>
                      <dd>{formatPercentBasisPoints(summary.savings_rate_basis_points)}</dd>
                    </div>
                    <div>
                      <dt>Renda comprometida</dt>
                      <dd>{formatPercentBasisPoints(summary.committed_rate_basis_points)}</dd>
                    </div>
                    <div>
                      <dt>Total de dívidas</dt>
                      <dd>{formatarCentavos(summary.total_debt_cents)}</dd>
                    </div>
                    <div>
                      <dt>Saldo previsto</dt>
                      <dd>{formatarCentavos(summary.projected_balance_cents)}</dd>
                    </div>
                  </dl>
                </section>
              </aside>
            </div>
          </>
        )}

        {!loading && !data && !error && (
          <p className="configuration-empty">Não foi possível carregar o dashboard.</p>
        )}
      </section>
    </main>
  );
}
