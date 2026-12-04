const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "";

function queryString(filters = {}) {
  const params = new URLSearchParams();
  for (const [field, value] of Object.entries(filters)) {
    if (value) params.set(field, value);
  }
  const query = params.toString();
  return query ? `?${query}` : "";
}

export const dashboardApi = {
  async get(filters = {}) {
    const response = await fetch(
      `${API_BASE}/api/dashboard${queryString(filters)}`,
      { credentials: "include" },
    );
    let payload;
    try {
      payload = await response.json();
    } catch {
      throw new Error("Não foi possível interpretar a resposta do servidor.");
    }
    if (!response.ok) {
      const error = new Error(
        payload.error ?? "Não foi possível carregar o dashboard.",
      );
      error.status = response.status;
      throw error;
    }
    return payload;
  },
};
