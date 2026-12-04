import { useEffect, useRef, useState } from "react";
import { PAGE_PATHS } from "./routes";

const NAV_ITEMS = [
  { page: "dashboard", label: "Dashboard", icon: "dashboard" },
  {
    page: "finance",
    label: "Financeiro",
    icon: "finance",
    children: [
      { page: "incomes", label: "Receitas", icon: "income" },
      { page: "expenses", label: "Despesas", icon: "expense" },
    ],
  },
  { page: "cards", label: "Cartões", icon: "cards" },
  { page: "investments", label: "Investimentos", icon: "investments" },
  { page: "debts", label: "Dívidas", icon: "debts" },
  { page: "goals", label: "Metas", icon: "goals" },
  { page: "configuration", label: "Configurações", icon: "configuration" },
];

const FINANCE_SUBMENU_TRANSITION_MS = 180;

function NavigationIcon({ name }) {
  const paths = {
    dashboard: (
      <>
        <rect x="3.5" y="3.5" width="7" height="7" rx="1.5" />
        <rect x="13.5" y="3.5" width="7" height="7" rx="1.5" />
        <rect x="3.5" y="13.5" width="7" height="7" rx="1.5" />
        <rect x="13.5" y="13.5" width="7" height="7" rx="1.5" />
      </>
    ),
    finance: (
      <>
        <path d="M4 7.5h15a2 2 0 0 1 2 2v9H5a2 2 0 0 1-2-2v-11a2 2 0 0 1 2-2h13" />
        <path d="M16 12h5m-5 0a2 2 0 1 0 0 4h5v-4h-5Z" />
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
    cards: (
      <>
        <rect x="3" y="5" width="18" height="14" rx="2.5" />
        <path d="M3 10h18m-14 5h4" />
      </>
    ),
    investments: (
      <>
        <path d="M4 19V5m0 14h17" />
        <path d="m7 15 4-4 3 2 6-7" />
        <path d="M16 6h4v4" />
      </>
    ),
    debts: (
      <>
        <path d="M7 7h12l-3-3m3 3-3 3M17 17H5l3 3m-3-3 3-3" />
      </>
    ),
    goals: (
      <>
        <circle cx="12" cy="12" r="9" />
        <circle cx="12" cy="12" r="5" />
        <circle cx="12" cy="12" r="1" />
      </>
    ),
    configuration: (
      <>
        <path d="M12 8.5a3.5 3.5 0 1 0 0 7 3.5 3.5 0 0 0 0-7Z" />
        <path d="m19.4 15 .1.1a1.7 1.7 0 1 1-2.4 2.4l-.1-.1a1.7 1.7 0 0 0-2.9 1.2v.2a1.7 1.7 0 1 1-3.4 0v-.2a1.7 1.7 0 0 0-2.9-1.2l-.1.1a1.7 1.7 0 1 1-2.4-2.4l.1-.1a1.7 1.7 0 0 0-1.2-2.9H4a1.7 1.7 0 1 1 0-3.4h.2a1.7 1.7 0 0 0 1.2-2.9l-.1-.1a1.7 1.7 0 1 1 2.4-2.4l.1.1a1.7 1.7 0 0 0 2.9-1.2V2a1.7 1.7 0 1 1 3.4 0v.2a1.7 1.7 0 0 0 2.9 1.2l.1-.1a1.7 1.7 0 1 1 2.4 2.4l-.1.1a1.7 1.7 0 0 0 1.2 2.9h.2a1.7 1.7 0 1 1 0 3.4h-.2a1.7 1.7 0 0 0-1.2 2.9Z" />
      </>
    ),
  };

  return (
    <svg aria-hidden="true" fill="none" viewBox="0 0 24 24">
      <g
        stroke="currentColor"
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth="1.7"
      >
        {paths[name]}
      </g>
    </svg>
  );
}

export default function AppNavigation({
  user,
  activePage,
  onNavigate,
  onLogout,
}) {
  const [collapsed, setCollapsed] = useState(() => (
    typeof window !== "undefined"
      && window.sessionStorage.getItem("valora-sidebar-collapsed") === "true"
  ));
  const activeFinancePage = activePage === "incomes" || activePage === "expenses";
  const [financeOpen, setFinanceOpen] = useState(activeFinancePage);
  const [financeRendered, setFinanceRendered] = useState(activeFinancePage);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);
  const userMenuRef = useRef(null);
  const menuRef = useRef(null);
  const triggerRef = useRef(null);
  const mobileTriggerRef = useRef(null);
  const initialFocusIndex = useRef(0);

  useEffect(() => {
    window.sessionStorage.setItem("valora-sidebar-collapsed", String(collapsed));
  }, [collapsed]);

  useEffect(() => {
    if (financeOpen || !financeRendered) return undefined;
    const timeoutId = window.setTimeout(
      () => setFinanceRendered(false),
      FINANCE_SUBMENU_TRANSITION_MS,
    );
    return () => window.clearTimeout(timeoutId);
  }, [financeOpen, financeRendered]);

  useEffect(() => {
    const page = document.querySelector(".configuration-page");
    if (!page) return undefined;
    page.setAttribute("data-sidebar-collapsed", String(collapsed));
    return () => page.removeAttribute("data-sidebar-collapsed");
  }, [collapsed]);

  useEffect(() => {
    if (!mobileOpen) return undefined;
    function closeOnEscape(event) {
      if (event.key !== "Escape") return;
      setMobileOpen(false);
      mobileTriggerRef.current?.focus();
    }
    document.addEventListener("keydown", closeOnEscape);
    return () => document.removeEventListener("keydown", closeOnEscape);
  }, [mobileOpen]);

  function focusMenuItem(index) {
    const items = menuRef.current?.querySelectorAll('[role="menuitem"]');
    if (!items?.length) return;
    const nextIndex = (index + items.length) % items.length;
    items[nextIndex].focus();
  }

  useEffect(() => {
    if (!menuOpen) return undefined;
    focusMenuItem(initialFocusIndex.current);
    function closeFromOutside(event) {
      if (!userMenuRef.current?.contains(event.target)) setMenuOpen(false);
    }
    function closeOnEscape(event) {
      if (event.key !== "Escape") return;
      setMenuOpen(false);
      triggerRef.current?.focus();
    }
    document.addEventListener("pointerdown", closeFromOutside);
    document.addEventListener("keydown", closeOnEscape);
    return () => {
      document.removeEventListener("pointerdown", closeFromOutside);
      document.removeEventListener("keydown", closeOnEscape);
    };
  }, [menuOpen]);

  function toggleUserMenu() {
    initialFocusIndex.current = 0;
    setMenuOpen((open) => !open);
  }

  function handleTriggerKeyDown(event) {
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      initialFocusIndex.current = event.key === "ArrowUp" ? 1 : 0;
      setMenuOpen(true);
    }
  }

  function handleMenuKeyDown(event) {
    if (!["ArrowDown", "ArrowUp", "Home", "End"].includes(event.key)) return;
    event.preventDefault();
    const items = menuRef.current?.querySelectorAll('[role="menuitem"]');
    const currentIndex = Array.from(items ?? []).indexOf(document.activeElement);
    if (event.key === "Home") focusMenuItem(0);
    else if (event.key === "End") focusMenuItem((items?.length ?? 1) - 1);
    else focusMenuItem(currentIndex + (event.key === "ArrowDown" ? 1 : -1));
  }

  function handleMenuBlur(event) {
    if (!userMenuRef.current?.contains(event.relatedTarget)) setMenuOpen(false);
  }

  const initials = user.name
    .trim()
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0])
    .join("")
    .toLocaleUpperCase("pt-BR") || "U";

  function followLink(event, page) {
    if (
      event.defaultPrevented
      || event.button !== 0
      || event.metaKey
      || event.ctrlKey
      || event.shiftKey
      || event.altKey
    ) return;
    event.preventDefault();
    onNavigate(page);
    setMobileOpen(false);
  }

  return (
    <>
      <button
        aria-controls="main-sidebar"
        aria-expanded={mobileOpen}
        aria-label={mobileOpen ? "Fechar navegação" : "Abrir navegação"}
        className="sidebar-mobile-trigger"
        onClick={() => setMobileOpen((open) => !open)}
        ref={mobileTriggerRef}
        type="button"
      >
        <span aria-hidden="true" />
        <span aria-hidden="true" />
        <span aria-hidden="true" />
      </button>
      {mobileOpen && (
        <button
          aria-label="Fechar navegação"
          className="sidebar-backdrop"
          onClick={() => setMobileOpen(false)}
          type="button"
        />
      )}
      <aside
        aria-label="Navegação e conta"
        className={`configuration-header${collapsed ? " is-collapsed" : ""}${mobileOpen ? " is-mobile-open" : ""}`}
        id="main-sidebar"
      >
        <div className="sidebar-brand-row">
          <a
            className="configuration-brand"
            href={PAGE_PATHS.dashboard}
            onClick={(event) => followLink(event, "dashboard")}
            aria-label="Valora - Dashboard"
          >
            <span className="brand-mark" aria-hidden="true">V</span>
            <span className="configuration-brand-name">valora</span>
          </a>
          <button
            aria-label={collapsed ? "Expandir menu lateral" : "Recolher menu lateral"}
            className="sidebar-collapse"
            onClick={() => setCollapsed((value) => !value)}
            title={collapsed ? "Expandir menu" : "Recolher menu"}
            type="button"
          >
            <svg aria-hidden="true" fill="none" viewBox="0 0 20 20">
              <path d={collapsed ? "m7 4 6 6-6 6" : "m13 4-6 6 6 6"} />
            </svg>
          </button>
          <button
            aria-label="Fechar navegação"
            className="sidebar-mobile-close"
            onClick={() => setMobileOpen(false)}
            type="button"
          >
            ×
          </button>
        </div>
        <nav className="primary-nav" aria-label="Navegação principal">
          {NAV_ITEMS.map(({ page, label, icon, children }) => (
            children ? (
              <div
                className={`sidebar-nav-group finance-nav-group${financeOpen ? " is-expanded" : ""}`}
                key={page}
              >
                <button
                  aria-controls="finance-submenu"
                  aria-expanded={financeOpen}
                  aria-label={label}
                  className={`sidebar-nav-toggle finance-toggle${financeOpen ? " is-expanded" : ""}${activeFinancePage ? " is-active" : ""}`}
                  onClick={(event) => {
                    event.stopPropagation();
                    if (!financeOpen) setFinanceRendered(true);
                    setFinanceOpen((open) => !open);
                  }}
                  title={collapsed ? label : undefined}
                  type="button"
                >
                  <span className="sidebar-nav-icon">
                    <NavigationIcon name={icon} />
                  </span>
                  <span className="sidebar-link-label">{label}</span>
                  <svg
                    aria-hidden="true"
                    className={`finance-chevron${financeOpen ? " is-open" : ""}`}
                    fill="none"
                    viewBox="0 0 16 16"
                  >
                    <path d="m3.5 6 4.5 4 4.5-4" />
                  </svg>
                </button>
                <div
                  aria-hidden={!financeOpen}
                  aria-label="Opções financeiras"
                  className={`finance-submenu${financeOpen ? " is-open" : " is-closing"}`}
                  id="finance-submenu"
                  inert={!financeOpen}
                  role="group"
                >
                  {financeRendered && children.map((child) => (
                    <a
                      aria-current={activePage === child.page ? "page" : undefined}
                      aria-label={child.label}
                      className={`finance-submenu-link${activePage === child.page ? " active" : ""}`}
                      href={PAGE_PATHS[child.page]}
                      key={child.page}
                      onClick={(event) => followLink(event, child.page)}
                      title={collapsed ? child.label : undefined}
                    >
                      <span className="sidebar-nav-icon">
                        <NavigationIcon name={child.icon} />
                      </span>
                      <span className="sidebar-link-label">{child.label}</span>
                    </a>
                  ))}
                </div>
              </div>
            ) : (
              <a
                aria-current={activePage === page ? "page" : undefined}
                aria-label={label}
                className={activePage === page ? "active" : ""}
                href={PAGE_PATHS[page]}
                key={page}
                onClick={(event) => followLink(event, page)}
                title={collapsed ? label : undefined}
              >
                <span className="sidebar-nav-icon">
                  <NavigationIcon name={icon} />
                </span>
                <span className="sidebar-link-label">{label}</span>
              </a>
            )
          ))}
        </nav>
        <div className="configuration-user">
          <div className="configuration-user-menu" onBlur={handleMenuBlur} ref={userMenuRef}>
            <button
              aria-controls="user-account-menu"
              aria-expanded={menuOpen}
              aria-haspopup="menu"
              aria-label={`Usuário: ${user.name}`}
              className="user-menu-trigger"
              onClick={toggleUserMenu}
              onKeyDown={handleTriggerKeyDown}
              ref={triggerRef}
              title={collapsed ? user.name : undefined}
              type="button"
            >
              <span className="user-avatar" aria-hidden="true">{initials}</span>
              <span className="user-menu-name">
                <span>Usuário</span>
                <strong>{user.name}</strong>
              </span>
              <svg
                aria-hidden="true"
                className={`user-menu-chevron${menuOpen ? " open" : ""}`}
                viewBox="0 0 16 16"
              >
                <path d="m3.5 6 4.5 4 4.5-4" />
              </svg>
            </button>
            {menuOpen && (
              <div
                aria-label="Menu do usuário"
                className="user-menu-popover"
                id="user-account-menu"
                onKeyDown={handleMenuKeyDown}
                ref={menuRef}
                role="menu"
              >
                <div className="user-menu-account" role="group" aria-label="Conta conectada">
                  <span>Conta conectada</span>
                  <strong>{user.name}</strong>
                  <span>{user.email}</span>
                </div>
                <button
                  onClick={() => onLogout({ switchAccount: true })}
                  role="menuitem"
                  type="button"
                >
                  Trocar de conta
                </button>
                <button
                  className="user-menu-logout"
                  onClick={() => onLogout()}
                  role="menuitem"
                  type="button"
                >
                  Sair
                </button>
              </div>
            )}
          </div>
        </div>
      </aside>
    </>
  );
}
