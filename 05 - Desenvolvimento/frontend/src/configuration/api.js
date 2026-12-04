import { fetchWithIdempotency } from "../api/idempotency.js";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "";

export class ConfigurationApiError extends Error {
  constructor(message, status, canDeactivate = false) {
    super(message);
    this.name = "ConfigurationApiError";
    this.status = status;
    this.canDeactivate = canDeactivate;
  }
}

async function request(path, { method = "GET", body, csrfToken } = {}) {
  const headers = {};
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (csrfToken) headers["X-CSRF-Token"] = csrfToken;

  const response = await fetchWithIdempotency(`${API_BASE}/api/configuration${path}`, {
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
    throw new ConfigurationApiError(
      payload.error ?? "Não foi possível concluir a solicitação.",
      response.status,
      payload.can_deactivate ?? false,
    );
  }
  return payload;
}

export const configurationApi = {
  get: () => request("?include_inactive=true"),
  transfers: () => request("/transfers"),
  create: (entity, body, csrfToken) =>
    request(`/${entity}`, { method: "POST", body, csrfToken }),
  update: (entity, id, body, csrfToken) =>
    request(`/${entity}/${id}`, { method: "PATCH", body, csrfToken }),
  delete: (entity, id, csrfToken) =>
    request(`/${entity}/${id}`, { method: "DELETE", csrfToken }),
  setActive: (entity, id, active, csrfToken) =>
    request(`/${entity}/${id}/${active ? "activate" : "deactivate"}`, {
      method: "POST",
      body: {},
      csrfToken,
    }),
  createTransfer: (body, csrfToken) =>
    request("/transfers", { method: "POST", body, csrfToken }),
  updatePreferences: (body, csrfToken) =>
    request("/preferences", { method: "PATCH", body, csrfToken }),
};

export async function ensureActiveConfigurationItem(
    configuration,
    entity,
    name,
    csrfToken,
) {
    const items = configuration?.[entity] ?? [];
    const normalizedName = name.trim().toLocaleLowerCase("pt-BR");
    const existing = items.find(
      (item) => item.name.trim().toLocaleLowerCase("pt-BR") === normalizedName,
    );
    if (!existing) {
      return configurationApi.create(entity, { name: name.trim() }, csrfToken);
    }
    if (!existing.active) {
      await configurationApi.setActive(entity, existing.id, true, csrfToken);
    }
    return { ...existing, active: 1 };
}
