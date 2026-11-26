export const PAGE_PATHS = {
  dashboard: "/dashboard",
  incomes: "/financeiro/receitas",
  expenses: "/financeiro/despesas",
  cards: "/cartoes",
  investments: "/investimentos",
  debts: "/dividas",
  goals: "/metas",
  configuration: "/configuracoes",
  login: "/",
};

const LEGACY_PATHS = {
  "/financeiro": "dashboard",
  "/receitas": "incomes",
  "/despesas": "expenses",
};

export function pageFromPath(pathname) {
  if (pathname === PAGE_PATHS.login) return "login";
  const legacyPage = LEGACY_PATHS[pathname];
  if (legacyPage) return legacyPage;

  const page = Object.entries(PAGE_PATHS).find(
    ([key, path]) => key !== "login" && path === pathname,
  );
  return page?.[0] ?? "dashboard";
}

export function pageForSession(page, authenticated) {
  return authenticated || page === "login" ? page : "login";
}

export function pathForPage(page) {
  return PAGE_PATHS[page] ?? PAGE_PATHS.dashboard;
}

export function activeNavigationPage(page) {
  return page;
}
