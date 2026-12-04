import { fetchWithIdempotency } from "../api/idempotency.js";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "";

async function request(path, { method = "GET", body, csrfToken } = {}) {
  const headers = {};
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (csrfToken) headers["X-CSRF-Token"] = csrfToken;

  const response = await fetchWithIdempotency(`${API_BASE}/api/investments${path}`, {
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

export const investmentsApi = {
  list: () => request(""),
  create: (body, csrfToken) =>
    request("", { method: "POST", body, csrfToken }),
  createMovement: (investmentId, body, csrfToken) =>
    request(`/${investmentId}/movements`, { method: "POST", body, csrfToken }),
  updateMovement: (investmentId, movementId, body, csrfToken) =>
    request(`/${investmentId}/movements/${movementId}`, {
      method: "PATCH",
      body,
      csrfToken,
    }),
  removeMovement: (investmentId, movementId, csrfToken) =>
    request(`/${investmentId}/movements/${movementId}`, {
      method: "DELETE",
      body: { confirmed: true },
      csrfToken,
    }),
};
