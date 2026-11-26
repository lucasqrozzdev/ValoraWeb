import { fetchWithIdempotency } from "../api/idempotency.js";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "";

async function request(path, { method = "GET", body, csrfToken } = {}) {
  const headers = {};
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (csrfToken) headers["X-CSRF-Token"] = csrfToken;

  const response = await fetchWithIdempotency(`${API_BASE}/api/goals${path}`, {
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

export const goalsApi = {
  list: () => request(""),
  create: (body, csrfToken) =>
    request("", { method: "POST", body, csrfToken }),
  update: (id, body, csrfToken) =>
    request(`/${id}`, { method: "PATCH", body, csrfToken }),
  delete: (id, csrfToken) =>
    request(`/${id}`, {
      method: "DELETE",
      body: { confirmed: true },
      csrfToken,
    }),
};
