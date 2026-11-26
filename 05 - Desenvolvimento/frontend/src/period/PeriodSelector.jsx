import { useEffect, useRef, useState } from "react";
import {
  createCustomPeriod,
  createPresetPeriod,
  formatPeriodLabel,
  shiftMonth,
  validateCustomPeriod,
} from "./period";

const PRESETS = [
  ["today", "Hoje"],
  ["week", "Esta semana"],
  ["current", "Este mês"],
  ["all", "Todo o período"],
  ["previous", "Mês passado"],
  ["next", "Próximo mês"],
  ["last12", "Últimos 12 meses"],
  ["custom", "Escolha o período"],
];

export default function PeriodSelector({
  period,
  currentPeriod,
  onSelect,
  loading = false,
  timeZone,
}) {
  const [menuOpen, setMenuOpen] = useState(false);
  const [customOpen, setCustomOpen] = useState(false);
  const [customStart, setCustomStart] = useState(period.start ?? currentPeriod.start);
  const [customEnd, setCustomEnd] = useState(period.end ?? currentPeriod.end);
  const [customError, setCustomError] = useState("");
  const rootRef = useRef(null);
  const menuRef = useRef(null);
  const triggerRef = useRef(null);
  const startRef = useRef(null);
  const focusIndex = useRef(0);

  useEffect(() => {
    if (menuOpen) {
      const items = menuRef.current?.querySelectorAll('[role="menuitemradio"]');
      items?.[focusIndex.current]?.focus();
    }
  }, [menuOpen]);

  useEffect(() => {
    if (customOpen) startRef.current?.focus();
  }, [customOpen]);

  useEffect(() => {
    function closeFromOutside(event) {
      if (!rootRef.current?.contains(event.target)) {
        setMenuOpen(false);
        setCustomOpen(false);
      }
    }
    function closeOnEscape(event) {
      if (event.key !== "Escape") return;
      setMenuOpen(false);
      setCustomOpen(false);
      triggerRef.current?.focus();
    }
    document.addEventListener("pointerdown", closeFromOutside);
    document.addEventListener("keydown", closeOnEscape);
    return () => {
      document.removeEventListener("pointerdown", closeFromOutside);
      document.removeEventListener("keydown", closeOnEscape);
    };
  }, []);

  function choosePreset(preset) {
    if (preset === "custom") {
      setCustomStart(period.start ?? currentPeriod.start);
      setCustomEnd(period.end ?? currentPeriod.end);
      setCustomError("");
      setMenuOpen(false);
      setCustomOpen(true);
      return;
    }
    onSelect(createPresetPeriod(preset, currentPeriod, new Date(), timeZone));
    setMenuOpen(false);
  }

  function applyCustomPeriod(event) {
    event.preventDefault();
    const validation = validateCustomPeriod(customStart, customEnd);
    if (!validation.valid) {
      setCustomError(validation.error);
      return;
    }
    onSelect(createCustomPeriod(customStart, customEnd));
    setCustomOpen(false);
    setCustomError("");
  }

  function handleMenuKeyDown(event) {
    if (!["ArrowDown", "ArrowUp", "Home", "End"].includes(event.key)) return;
    event.preventDefault();
    const items = menuRef.current?.querySelectorAll('[role="menuitemradio"]');
    const currentIndex = Array.from(items ?? []).indexOf(document.activeElement);
    if (event.key === "Home") focusIndex.current = 0;
    else if (event.key === "End") focusIndex.current = (items?.length ?? 1) - 1;
    else {
      const offset = event.key === "ArrowDown" ? 1 : -1;
      focusIndex.current = (currentIndex + offset + PRESETS.length) % PRESETS.length;
    }
    items?.[focusIndex.current]?.focus();
  }

  function handleBlur(event) {
    if (!rootRef.current?.contains(event.relatedTarget)) {
      setMenuOpen(false);
      setCustomOpen(false);
    }
  }

  const monthView = period.type === "month";

  return (
    <div className="period-control-row">
      <div className="period-selector" onBlur={handleBlur} ref={rootRef}>
        <div className="period-selector-pill">
          <button
            aria-label="Mês anterior"
            className="period-arrow"
            disabled={!monthView || loading}
            onClick={() => onSelect(shiftMonth(period, -1))}
            type="button"
          >
            ‹
          </button>
          <button
            aria-controls="period-selector-menu"
            aria-expanded={menuOpen}
            aria-haspopup="menu"
            className="period-label"
            onClick={() => setMenuOpen((open) => !open)}
            onKeyDown={(event) => {
              if (!["ArrowDown", "ArrowUp"].includes(event.key)) return;
              event.preventDefault();
              focusIndex.current = event.key === "ArrowUp" ? PRESETS.length - 1 : 0;
              setMenuOpen(true);
            }}
            ref={triggerRef}
            type="button"
          >
            {formatPeriodLabel(period)}
            <svg
              aria-hidden="true"
              className={`period-label-chevron${menuOpen ? " is-open" : ""}`}
              fill="none"
              viewBox="0 0 16 16"
            >
              <path d="m3.5 6 4.5 4 4.5-4" />
            </svg>
          </button>
          <button
            aria-label="Próximo mês"
            className="period-arrow"
            disabled={!monthView || loading}
            onClick={() => onSelect(shiftMonth(period, 1))}
            type="button"
          >
            ›
          </button>
        </div>
        {menuOpen && (
          <div
            aria-label="Selecionar período"
            className="period-menu"
            id="period-selector-menu"
            onKeyDown={handleMenuKeyDown}
            ref={menuRef}
            role="menu"
          >
            {PRESETS.map(([preset, label], index) => {
              const active = period.preset === preset
                || (preset === "custom" && period.type === "custom");
              return (
                <button
                  aria-checked={active}
                  className={active ? "active" : ""}
                  key={preset}
                  onClick={() => {
                    focusIndex.current = index;
                    choosePreset(preset);
                  }}
                  role="menuitemradio"
                  type="button"
                >
                  {label}
                </button>
              );
            })}
          </div>
        )}
        {customOpen && (
          <form
            aria-label="Escolha o período"
            className="period-custom-panel"
            onSubmit={applyCustomPeriod}
            role="dialog"
          >
            <div className="field">
              <label htmlFor="custom-period-start">Início</label>
              <input
                aria-required="true"
                id="custom-period-start"
                onChange={(event) => {
                  setCustomStart(event.target.value);
                  setCustomError("");
                }}
                ref={startRef}
                type="date"
                value={customStart}
              />
            </div>
            <div className="field">
              <label htmlFor="custom-period-end">Fim</label>
              <input
                aria-required="true"
                id="custom-period-end"
                onChange={(event) => {
                  setCustomEnd(event.target.value);
                  setCustomError("");
                }}
                type="date"
                value={customEnd}
              />
            </div>
            {customError && <p className="period-error" role="alert">{customError}</p>}
            <div className="period-custom-actions">
              <button
                className="button button-secondary"
                onClick={() => {
                  setCustomOpen(false);
                  setCustomError("");
                }}
                type="button"
              >
                Cancelar
              </button>
              <button className="button button-primary" type="submit">Aplicar</button>
            </div>
          </form>
        )}
      </div>
      {loading && <span className="period-loading" role="status">Carregando lançamentos…</span>}
    </div>
  );
}
