import { fetchWithIdempotency } from "../api/idempotency.js";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "";

async function request(path, { method = "GET", body, csrfToken } = {}) {
  const headers = {};
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (csrfToken) headers["X-CSRF-Token"] = csrfToken;

  const response = await fetchWithIdempotency(`${API_BASE}/api/expenses${path}`, {
    method,
    credentials: "include",
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  let payload;
  try {
    payload = await response.json();
  } catch {
    throw new Error("Não foi possível interpretar a resposta do servidor.");
  }
  if (!response.ok) {
    const error = new Error(
      payload.error ?? "Não foi possível concluir a solicitação.",
    );
    error.status = response.status;
    throw error;
  }
  return payload;
}

function queryString(filters) {
  const params = new URLSearchParams();
  for (const [field, value] of Object.entries(filters)) {
    if (value) params.set(field, value);
  }
  const query = params.toString();
  return query ? `?${query}` : "";
}

export const expensesApi = {
  list: (filters = {}) => request(queryString(filters)),
  create: (body, csrfToken) =>
    request("", { method: "POST", body, csrfToken }),
  update: (id, body, csrfToken) =>
    request(`/${id}`, { method: "PATCH", body, csrfToken }),
  remove: (id, csrfToken) =>
    request(`/${id}`, {
      method: "DELETE",
      body: { confirmed: true },
      csrfToken,
    }),
  pay: (id, body, csrfToken) =>
    request(`/${id}/pay`, { method: "POST", body, csrfToken }),
  generateRecurrences: (throughDate, csrfToken) =>
    request("/recurrences/generate", {
      method: "POST",
      body: { through_date: throughDate },
      csrfToken,
    }),
};
