const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "";

export class ApiError extends Error {
  constructor(message, status, field = null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.field = field;
  }
}

async function request(path, { method = "GET", body, csrfToken, responseType } = {}) {
  const headers = {};
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (csrfToken) headers["X-CSRF-Token"] = csrfToken;

  const response = await fetch(`${API_BASE}/api/auth${path}`, {
    method,
    credentials: "include",
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
  });

  if (!response.ok) {
    let payload;
    try {
      payload = await response.json();
    } catch {
      payload = {};
    }
    throw new ApiError(
      payload.error ?? "Não foi possível concluir a solicitação.",
      response.status,
      payload.field ?? null,
    );
  }
  if (responseType === "blob") return response.blob();
  try {
    return await response.json();
  } catch {
    throw new Error("Não foi possível interpretar a resposta do servidor.");
  }
}

export const authApi = {
  legal: () => request("/legal"),
  session: () => request("/session"),
  exportData: () => request("/export", { responseType: "blob" }),
  closeAccount: (password, csrfToken) =>
    request("/close", { method: "POST", body: { password }, csrfToken }),
  register: (body) => request("/register", { method: "POST", body }),
  login: (body) => request("/login", { method: "POST", body }),
  logout: (csrfToken) =>
    request("/logout", { method: "POST", body: {}, csrfToken }),
  requestPasswordReset: (body) =>
    request("/password-reset/request", { method: "POST", body }),
  confirmPasswordReset: (body) =>
    request("/password-reset/confirm", { method: "POST", body }),
};
