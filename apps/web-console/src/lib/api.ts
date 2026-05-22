export const API_BASE = "/api/v1";

export function getAuthHeaders(): Record<string, string> {
  const stored = localStorage.getItem("aegis-auth");
  if (!stored) return {};
  try {
    return JSON.parse(stored);
  } catch {
    return {};
  }
}

export function setAuthHeaders(headers: Record<string, string>) {
  localStorage.setItem("aegis-auth", JSON.stringify(headers));
}

export function getAuthDisplay(): string {
  const h = getAuthHeaders();
  return [
    h["X-User-Role"] || "?",
    h["X-Tenant-Id"] || "?",
  ].join(" / ");
}

export async function apiPost<TReq, TRes>(path: string, body: TReq): Promise<TRes> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...getAuthHeaders(),
  };
  const res = await fetch(`${API_BASE}${path}`, {
    method: "POST",
    headers,
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    const err = await res.text();
    throw new Error(`API ${res.status}: ${err}`);
  }
  return res.json();
}

export async function apiGet<TRes>(path: string): Promise<TRes> {
  const auth = getAuthHeaders();
  const headers: Record<string, string> = Object.keys(auth).length > 0 ? auth : {};
  const res = await fetch(`${API_BASE}${path}`, { headers });
  if (!res.ok) {
    const err = await res.text();
    throw new Error(`API ${res.status}: ${err}`);
  }
  return res.json();
}

export async function apiGetText(path: string): Promise<string> {
  const auth = getAuthHeaders();
  const headers: Record<string, string> = Object.keys(auth).length > 0 ? auth : {};
  const res = await fetch(`${API_BASE}${path}`, { headers });
  if (!res.ok) {
    const err = await res.text();
    throw new Error(`API ${res.status}: ${err}`);
  }
  return res.text();
}

export async function apiPostStream(
  path: string,
  body: Record<string, unknown>,
): Promise<ReadableStream<Uint8Array>> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...getAuthHeaders(),
  };
  const res = await fetch(`${API_BASE}${path}`, {
    method: "POST",
    headers,
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    const err = await res.text();
    throw new Error(`API ${res.status}: ${err}`);
  }
  if (!res.body) {
    throw new Error("No response body");
  }
  return res.body;
}

export async function apiDelete<TRes>(path: string): Promise<TRes> {
  const auth = getAuthHeaders();
  const res = await fetch(`${API_BASE}${path}`, {
    method: "DELETE",
    headers: auth,
  });
  if (!res.ok) {
    const err = await res.text();
    throw new Error(`API ${res.status}: ${err}`);
  }
  return res.json();
}
