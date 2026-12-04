const pendingKeys = new Map();

export function clearPendingRequests() {
  pendingKeys.clear();
}

export async function fetchWithIdempotency(url, options = {}) {
  const method = (options.method ?? "GET").toUpperCase();
  if (!["POST", "PUT", "PATCH", "DELETE"].includes(method)) {
    return fetch(url, options);
  }

  const body = options.body ?? "";
  const signature = `${method}\0${url}\0${body}`;
  let key = pendingKeys.get(signature);
  if (!key) {
    key = crypto.randomUUID();
    pendingKeys.set(signature, key);
  }

  const headers = new Headers(options.headers);
  headers.set("Idempotency-Key", key);
  const response = await fetch(url, { ...options, headers });
  if (response.status < 500 && pendingKeys.get(signature) === key) {
    pendingKeys.delete(signature);
  }
  return response;
}
