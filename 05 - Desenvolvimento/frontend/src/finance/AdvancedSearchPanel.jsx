export default function AdvancedSearchPanel({
  children,
  id,
  onClear,
  onSubmit,
  open,
  pending,
}) {
  return (
    <div
      aria-hidden={!open}
      className={`advanced-search${open ? " is-open" : ""}`}
      id={id}
      inert={!open}
    >
      <div className="advanced-search-clip">
        <form className="advanced-search-panel" onSubmit={onSubmit}>
          <div className="advanced-search-grid">{children}</div>
          <div className="advanced-search-actions">
            <button className="button button-primary" disabled={pending} type="submit">
              Buscar
            </button>
            <button
              className="button button-secondary"
              disabled={pending}
              onClick={onClear}
              type="button"
            >
              Limpar
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
