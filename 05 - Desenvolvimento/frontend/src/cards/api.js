import { fetchWithIdempotency } from "../api/idempotency.js";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "";

async function request(path, { method = "GET", body, csrfToken } = {}) {
  const headers = {};
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (csrfToken) headers["X-CSRF-Token"] = csrfToken;

  const response = await fetchWithIdempotency(`${API_BASE}/api/cards${path}`, {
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
    throw new Error(payload.error ?? "Não foi possível concluir a solicitação.");
  }
  return payload;
}

export const cardsApi = {
  list: () => request(""),
  create: (body, csrfToken) =>
    request("", { method: "POST", body, csrfToken }),
  update: (id, body, csrfToken) =>
    request(`/${id}`, { method: "PATCH", body, csrfToken }),
  setActive: (id, active, csrfToken) =>
    request(`/${id}/${active ? "activate" : "deactivate"}`, {
      method: "POST",
      body: {},
      csrfToken,
    }),
  history: (id) => request(`/${id}/history`),
  panel: (id, competence = "") =>
    request(`/${id}/panel${competence ? `?competence=${encodeURIComponent(competence)}` : ""}`),
  purchases: (id) => request(`/${id}/purchases`),
  invoices: (id) => request(`/${id}/invoices`),
  invoice: (cardId, invoiceId) =>
    request(`/${cardId}/invoices/${invoiceId}`),
  payInvoice: (cardId, invoiceId, body, csrfToken) =>
    request(`/${cardId}/invoices/${invoiceId}/pay`, {
      method: "POST",
      body,
      csrfToken,
    }),
  createPurchase: (cardId, body, csrfToken) =>
    request(`/${cardId}/purchases`, { method: "POST", body, csrfToken }),
  updatePurchase: (cardId, purchaseId, body, csrfToken) =>
    request(`/${cardId}/purchases/${purchaseId}`, {
      method: "PATCH",
      body,
      csrfToken,
    }),
  cancelPurchase: (cardId, purchaseId, csrfToken) =>
    request(`/${cardId}/purchases/${purchaseId}/cancel`, {
      method: "POST",
      body: { confirmed: true },
      csrfToken,
    }),
};
