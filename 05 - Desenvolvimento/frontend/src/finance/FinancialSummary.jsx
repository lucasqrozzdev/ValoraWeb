const ICONS = {
  total: "M4 7.5h16M6 4.5h12a2 2 0 0 1 2 2v11a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2v-11a2 2 0 0 1 2-2Zm3 8h6",
  received: "m5 12 4.5 4.5L19 7",
  pending: "M12 7v5l3 2M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0Z",
  overdue: "M12 8v5m0 3h.01M10.3 4.8 2.8 18a1.8 1.8 0 0 0 1.6 2.7h15.2a1.8 1.8 0 0 0 1.6-2.7L13.7 4.8a2 2 0 0 0-3.4 0Z",
};

export default function FinancialSummary({ items, label }) {
  return (
    <section className="financial-summary-grid" aria-label={label}>
      {items.map((item) => (
        <article className={`financial-summary-card tone-${item.tone}`} key={item.title}>
          <div className="financial-summary-heading">
            <span className="financial-summary-icon" aria-hidden="true">
              <svg fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path d={ICONS[item.icon]} strokeLinecap="round" strokeLinejoin="round" strokeWidth="1.8" />
              </svg>
            </span>
            <span className="financial-summary-title">{item.title}</span>
          </div>
          <strong>{item.value}</strong>
          <span className="financial-summary-detail">{item.detail}</span>
        </article>
      ))}
    </section>
  );
}
