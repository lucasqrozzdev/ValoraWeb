import { useEffect, useRef, useState } from "react";
import { authApi } from "./auth/api";
import { emailError, passwordError, registrationErrors } from "./auth/validation";
import { clearPendingRequests } from "./api/idempotency";
import CardPage from "./cards/CardPage";
import ConfigurationPage from "./configuration/ConfigurationPage";
import ExpensePage from "./expenses/ExpensePage";
import IncomePage from "./incomes/IncomePage";
import DebtPage from "./debts/DebtPage";
import InvestmentPage from "./investments/InvestmentPage";
import DashboardPage from "./dashboard/DashboardPage";
import GoalsPage from "./goals/GoalsPage";
import {
  pageForSession,
  pageFromPath,
  pathForPage,
} from "./navigation/routes";

const initialForm = {
  name: "",
  email: "",
  password: "",
  confirmation: "",
  acceptedTerms: false,
};

function PasswordField({
  id,
  label,
  value,
  onChange,
  visible,
  onToggle,
  error,
  autoComplete,
}) {
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      <div className="password-control">
        <input
          id={id}
          name={id}
          type={visible ? "text" : "password"}
          value={value}
          onChange={onChange}
          autoComplete={autoComplete}
          aria-invalid={Boolean(error)}
          aria-describedby={error ? `${id}-error` : undefined}
          required
        />
        <button
          className="password-toggle"
          type="button"
          aria-label={visible ? "Ocultar senha" : "Mostrar senha"}
          onClick={onToggle}
        >
          {visible ? "Ocultar" : "Mostrar"}
        </button>
      </div>
      {error && (
        <span className="field-error" id={`${id}-error`}>
          {error}
        </span>
      )}
    </div>
  );
}

function LegalDialog({ document, onClose }) {
  if (!document) return null;
  return (
    <div className="dialog-backdrop" onMouseDown={(event) => {
      if (event.target === event.currentTarget) onClose();
    }}>
      <section
        aria-labelledby="legal-title"
        aria-modal="true"
        className="legal-dialog"
        role="dialog"
      >
        <div className="dialog-heading">
          <div>
            <h2 id="legal-title">{document.title}</h2>
            <p>{document.status} · versão {document.version}</p>
          </div>
          <button
            type="button"
            className="icon-button"
            aria-label="Fechar documento"
            onClick={onClose}
          >
            ×
          </button>
        </div>
        {document.paragraphs.map((paragraph) => (
          <p key={paragraph}>{paragraph}</p>
        ))}
        <button className="button button-secondary dialog-close" onClick={onClose}>
          Fechar
        </button>
      </section>
    </div>
  );
}

export default function App() {
  const [resetToken] = useState(
    () => new URLSearchParams(window.location.search).get("reset_token") ?? "",
  );
  const [mode, setMode] = useState(resetToken ? "reset" : "login");
  const [form, setForm] = useState(initialForm);
  const [passwordVisible, setPasswordVisible] = useState({});
  const [fieldErrors, setFieldErrors] = useState({});
  const [message, setMessage] = useState("");
  const [errorMessage, setErrorMessage] = useState("");
  const [legal, setLegal] = useState(null);
  const [legalDocument, setLegalDocument] = useState(null);
  const [user, setUser] = useState(null);
  const [csrfToken, setCsrfToken] = useState("");
  const [authChecked, setAuthChecked] = useState(false);
  const [focusLoginEmail, setFocusLoginEmail] = useState(false);
  const [pending, setPending] = useState(false);
  const [signedInPage, setSignedInPage] = useState(
    () => pageFromPath(window.location.pathname),
  );
  const [cardPurchaseTarget, setCardPurchaseTarget] = useState(null);
  const [debtTargetId, setDebtTargetId] = useState(null);
  const emailInputRef = useRef(null);

  function navigate(page, { replace = false } = {}) {
    const path = pathForPage(page);
    if (window.location.pathname !== path) {
      const method = replace ? "replaceState" : "pushState";
      window.history[method]({}, "", path);
    }
    const destinationPage = pageFromPath(path);
    setSignedInPage(destinationPage === "login" ? "dashboard" : destinationPage);
  }

  useEffect(() => {
    if (resetToken) {
      window.history.replaceState({}, "", window.location.pathname);
    }
    authApi.legal()
      .then(setLegal)
      .catch((error) => setErrorMessage(error.message));
    authApi.session()
      .then((session) => {
        if (session.authenticated) {
          setUser(session.user);
          setCsrfToken(session.csrf_token);
          if (window.location.pathname === "/") {
            navigate("dashboard", { replace: true });
          } else if (window.location.pathname === "/financeiro") {
            navigate("dashboard", { replace: true });
          } else {
            setSignedInPage(pageFromPath(window.location.pathname));
          }
        } else if (pageFromPath(window.location.pathname) !== "login") {
          navigate("login", { replace: true });
        }
      })
      .catch((error) => {
        setErrorMessage(error.message);
        if (pageFromPath(window.location.pathname) !== "login") {
          navigate("login", { replace: true });
        }
      })
      .finally(() => setAuthChecked(true));
  }, [resetToken]);

  useEffect(() => {
    if (!authChecked) return undefined;
    function restorePage() {
      const requestedPage = pageFromPath(window.location.pathname);
      const accessiblePage = pageForSession(requestedPage, Boolean(user));
      const destination = user && accessiblePage === "login"
        ? "dashboard"
        : accessiblePage;
      const destinationPath = pathForPage(destination);
      if (window.location.pathname !== destinationPath) {
        window.history.replaceState({}, "", destinationPath);
      }
      setSignedInPage(destination === "login" ? "dashboard" : destination);
    }
    window.addEventListener("popstate", restorePage);
    return () => window.removeEventListener("popstate", restorePage);
  }, [authChecked, user]);

  useEffect(() => {
    if (focusLoginEmail && mode === "login" && !user) {
      emailInputRef.current?.focus();
      setFocusLoginEmail(false);
    }
  }, [focusLoginEmail, mode, user]);

  function change(field, value) {
    setForm((current) => ({ ...current, [field]: value }));
    setFieldErrors((current) => ({ ...current, [field]: "" }));
  }

  function showMode(nextMode) {
    setMode(nextMode);
    setForm(initialForm);
    setFieldErrors({});
    setMessage("");
    setErrorMessage("");
    setPasswordVisible({});
  }

  async function clearClientData() {
    clearPendingRequests();
    window.localStorage.clear();
    window.sessionStorage.clear();
    if (window.caches) {
      const cacheNames = await window.caches.keys();
      await Promise.all(cacheNames.map((cacheName) => window.caches.delete(cacheName)));
    }
  }

  async function finishLogout(switchAccount) {
    setUser(null);
    setCsrfToken("");
    setCardPurchaseTarget(null);
    setDebtTargetId(null);
    setFocusLoginEmail(switchAccount);
    showMode("login");
    navigate("login", { replace: true });
    try {
      await clearClientData();
      setMessage("Você saiu da conta");
    } catch (error) {
      setErrorMessage(
        `A sessão foi encerrada, mas não foi possível limpar todos os dados locais: ${error.message}`,
      );
    }
  }

  function togglePassword(field) {
    setPasswordVisible((current) => ({ ...current, [field]: !current[field] }));
  }

  async function submit(event) {
    event.preventDefault();
    setFieldErrors({});
    setErrorMessage("");
    setMessage("");

    let validation = {};
    if (mode === "register") {
      validation = registrationErrors(form);
    } else if (mode === "login" || mode === "recovery") {
      const emailValidation = emailError(form.email);
      if (emailValidation) validation.email = emailValidation;
    } else if (mode === "reset") {
      const passwordValidation = passwordError(form.password, form.confirmation);
      if (passwordValidation) {
        validation[form.password !== form.confirmation ? "confirmation" : "password"] =
          passwordValidation;
      }
    }
    if (Object.keys(validation).length) {
      setFieldErrors(validation);
      return;
    }

    setPending(true);
    try {
      if (mode === "register") {
        const session = await authApi.register({
          name: form.name,
          email: form.email,
          password: form.password,
          confirmation: form.confirmation,
          accepted_terms: form.acceptedTerms,
        });
        setUser(session.user);
        setCsrfToken(session.csrf_token);
        setFocusLoginEmail(false);
        navigate("dashboard", { replace: true });
      } else if (mode === "login") {
        const session = await authApi.login({
          email: form.email,
          password: form.password,
        });
        setUser(session.user);
        setCsrfToken(session.csrf_token);
        setFocusLoginEmail(false);
        navigate("dashboard", { replace: true });
      } else if (mode === "recovery") {
        const result = await authApi.requestPasswordReset({ email: form.email });
        setMessage(result.message);
      } else {
        const result = await authApi.confirmPasswordReset({
          token: resetToken,
          password: form.password,
          confirmation: form.confirmation,
        });
        setUser(null);
        setCsrfToken("");
        showMode("login");
        setMessage(result.message);
      }
    } catch (error) {
      if (error.field) {
        setFieldErrors({ [error.field]: error.message });
      } else {
        setErrorMessage(error.message);
      }
    } finally {
      setPending(false);
    }
  }

  async function logout({ switchAccount = false } = {}) {
    setPending(true);
    setErrorMessage("");
    try {
      await authApi.logout(csrfToken);
      await finishLogout(switchAccount);
    } catch (error) {
      if (error.status === 401) {
        await finishLogout(switchAccount);
      } else {
        setErrorMessage(error.message);
      }
    } finally {
      setPending(false);
    }
  }

  if (user && mode !== "reset") {
    if (signedInPage === "dashboard") {
      return (
        <DashboardPage
          user={user}
          onLogout={logout}
          onOpenCards={() => navigate("cards")}
          onOpenDebts={() => navigate("debts")}
          onOpenExpenses={() => navigate("expenses")}
          onOpenIncomes={() => navigate("incomes")}
          onOpenInvestments={() => navigate("investments")}
          onOpenGoals={() => navigate("goals")}
          onOpenSettings={() => navigate("configuration")}
          onNavigate={navigate}
        />
      );
    }
    if (signedInPage === "goals") {
      return (
        <GoalsPage
          csrfToken={csrfToken}
          onLogout={logout}
          onOpenDashboard={() => navigate("dashboard")}
          onNavigate={navigate}
          user={user}
        />
      );
    }
    if (signedInPage === "cards") {
      return (
        <CardPage
          csrfToken={csrfToken}
          onPurchaseTargetHandled={() => setCardPurchaseTarget(null)}
          onLogout={logout}
          onOpenDashboard={() => navigate("dashboard")}
          onOpenExpenses={() => navigate("expenses")}
          onOpenIncomes={() => navigate("incomes")}
          onOpenSettings={() => navigate("configuration")}
          onNavigate={navigate}
          purchaseTarget={cardPurchaseTarget}
          user={user}
        />
      );
    }
    if (signedInPage === "expenses") {
      return (
        <ExpensePage
          csrfToken={csrfToken}
          onLogout={logout}
          onOpenDashboard={() => navigate("dashboard")}
          onOpenCards={(target) => {
            setCardPurchaseTarget(target ?? null);
            navigate("cards");
          }}
          onOpenIncomes={() => navigate("incomes")}
          onOpenDebts={(debtId) => {
            setDebtTargetId(debtId);
            navigate("debts");
          }}
          onOpenSettings={() => navigate("configuration")}
          onNavigate={navigate}
          user={user}
        />
      );
    }
    if (signedInPage === "incomes") {
      return (
        <IncomePage
          csrfToken={csrfToken}
          onLogout={logout}
          onOpenDashboard={() => navigate("dashboard")}
          onOpenCards={() => navigate("cards")}
          onOpenExpenses={() => navigate("expenses")}
          onOpenSettings={() => navigate("configuration")}
          onNavigate={navigate}
          user={user}
        />
      );
    }
    if (signedInPage === "investments") {
      return (
        <InvestmentPage
          csrfToken={csrfToken}
          onLogout={logout}
          onOpenDashboard={() => navigate("dashboard")}
          onOpenDebts={() => navigate("debts")}
          onOpenExpenses={() => navigate("expenses")}
          onOpenSettings={() => navigate("configuration")}
          onNavigate={navigate}
          user={user}
        />
      );
    }
    if (signedInPage === "debts") {
      return (
        <DebtPage
          csrfToken={csrfToken}
          onLogout={logout}
          onOpenDashboard={() => navigate("dashboard")}
          onOpenInvestments={() => navigate("investments")}
          onOpenExpenses={() => navigate("expenses")}
          onOpenSettings={() => navigate("configuration")}
          targetDebtId={debtTargetId}
          onTargetHandled={() => setDebtTargetId(null)}
          onNavigate={navigate}
          user={user}
        />
      );
    }
    return (
      <ConfigurationPage
        csrfToken={csrfToken}
        errorMessage={errorMessage}
        onLogout={logout}
        onOpenDashboard={() => navigate("dashboard")}
        onOpenCards={() => navigate("cards")}
        onOpenExpenses={() => navigate("expenses")}
        onOpenIncomes={() => navigate("incomes")}
        onOpenInvestments={() => navigate("investments")}
        onOpenDebts={() => navigate("debts")}
        onNavigate={navigate}
        onAccountClosed={(result) => {
          setUser(null);
          setCsrfToken("");
          showMode("login");
          setMessage(
            result.backup_cleanup_complete
              ? "A conta e os dados foram removidos."
              : "A conta foi encerrada, mas a limpeza dos backups precisa de atenção do responsável pelo sistema.",
          );
        }}
        user={user}
      />
    );
  }

  const titles = {
    login: ["Entrar no Valora", "Organize suas finanças pessoais."],
    register: ["Criar sua conta", "Comece a organizar suas finanças."],
    recovery: ["Recuperar senha", "Enviaremos as instruções para o e-mail informado."],
    reset: ["Redefinir senha", "Escolha uma nova senha para sua conta."],
  };
  const [title, subtitle] = titles[mode];

  return (
    <main className="auth-page">
      <section className="auth-card">
        <Brand />
        <h1>{title}</h1>
        <p className="subtitle">{subtitle}</p>
        {message && <p className="form-message success" role="status">{message}</p>}
        {errorMessage && <p className="form-message error" role="alert">{errorMessage}</p>}
        {mode === "register" && legal && (
          <div className="draft-notice">
            Os textos legais disponíveis são rascunhos pendentes de validação.
          </div>
        )}

        <form className="auth-form" onSubmit={submit} noValidate>
          {mode === "register" && (
            <div className="field">
              <label htmlFor="name">Nome completo</label>
              <input
                autoComplete="name"
                id="name"
                value={form.name}
                onChange={(event) => change("name", event.target.value)}
                aria-invalid={Boolean(fieldErrors.name)}
                aria-describedby={fieldErrors.name ? "name-error" : undefined}
                required
              />
              {fieldErrors.name && <span className="field-error" id="name-error">{fieldErrors.name}</span>}
            </div>
          )}

          {(mode === "login" || mode === "register" || mode === "recovery") && (
            <div className="field">
              <label htmlFor="email">E-mail</label>
              <input
                autoComplete="email"
                id="email"
                ref={emailInputRef}
                type="email"
                value={form.email}
                onChange={(event) => {
                  setFocusLoginEmail(false);
                  change("email", event.target.value);
                }}
                aria-invalid={Boolean(fieldErrors.email)}
                aria-describedby={fieldErrors.email ? "email-error" : undefined}
                required
              />
              {fieldErrors.email && <span className="field-error" id="email-error">{fieldErrors.email}</span>}
            </div>
          )}

          {(mode === "login" || mode === "register" || mode === "reset") && (
            <PasswordField
              id="password"
              label={mode === "login" ? "Senha" : "Nova senha"}
              value={form.password}
              onChange={(event) => change("password", event.target.value)}
              visible={Boolean(passwordVisible.password)}
              onToggle={() => togglePassword("password")}
              error={fieldErrors.password}
              autoComplete={mode === "login" ? "current-password" : "new-password"}
            />
          )}

          {(mode === "register" || mode === "reset") && (
            <PasswordField
              id="confirmation"
              label="Confirme a senha"
              value={form.confirmation}
              onChange={(event) => change("confirmation", event.target.value)}
              visible={Boolean(passwordVisible.confirmation)}
              onToggle={() => togglePassword("confirmation")}
              error={fieldErrors.confirmation}
              autoComplete="new-password"
            />
          )}

          {mode === "register" && (
            <div className="field">
              <label className="check-row" htmlFor="acceptedTerms">
                <input
                  id="acceptedTerms"
                  type="checkbox"
                  checked={form.acceptedTerms}
                  onChange={(event) => change("acceptedTerms", event.target.checked)}
                  aria-invalid={Boolean(fieldErrors.accepted_terms)}
                  aria-describedby={fieldErrors.accepted_terms ? "terms-error" : undefined}
                />
                <span>Li e aceito os documentos de uso e privacidade.</span>
              </label>
              <div className="legal-links">
                <button type="button" onClick={() => setLegalDocument(legal?.terms)}>
                  Ler termos de uso
                </button>
                <button type="button" onClick={() => setLegalDocument(legal?.privacy)}>
                  Ler política de privacidade
                </button>
              </div>
              {fieldErrors.accepted_terms && (
                <span className="field-error" id="terms-error">{fieldErrors.accepted_terms}</span>
              )}
            </div>
          )}

          <button className="button button-primary submit-button" disabled={pending}>
            {pending
              ? "Aguarde..."
              : { login: "Entrar", register: "Criar conta", recovery: "Enviar link", reset: "Salvar nova senha" }[mode]}
          </button>
        </form>

        <nav className="auth-links" aria-label="Opções de autenticação">
          {mode === "login" && (
            <>
              <button type="button" onClick={() => showMode("recovery")}>Esqueceu sua senha?</button>
              <span>Não tem uma conta? <button type="button" onClick={() => showMode("register")}>Criar conta</button></span>
            </>
          )}
          {mode !== "login" && mode !== "reset" && (
            <button type="button" onClick={() => showMode("login")}>Voltar ao login</button>
          )}
          {mode === "reset" && (
            <button type="button" onClick={() => showMode("login")}>Voltar ao login</button>
          )}
        </nav>
      </section>
      <LegalDialog document={legalDocument} onClose={() => setLegalDocument(null)} />
    </main>
  );
}

function Brand() {
  return (
    <div className="brand" aria-label="Valora">
      <span className="brand-mark" aria-hidden="true">V</span>
      <span>valora</span>
    </div>
  );
}
