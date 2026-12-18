const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000/api/v1";

export function getToken(): string {
  return localStorage.getItem("smarthire_token") || "";
}

export function setToken(token: string): void {
  if (token) {
    localStorage.setItem("smarthire_token", token);
  } else {
    localStorage.removeItem("smarthire_token");
  }
}

interface RequestOptions extends RequestInit {
  responseType?: "json" | "blob";
}

export async function apiRequest<T = any>(path: string, options: RequestOptions = {}): Promise<T> {
  const token = getToken();
  const headers: Record<string, string> = {
    ...((options.headers as Record<string, string>) || {}),
  };

  if (!(options.body instanceof FormData) && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (res.status === 401) {
    setToken("");
  }

  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const errJson = await res.json();
      detail = errJson.detail || JSON.stringify(errJson);
    } catch {
      // ignore non-json error
    }
    const err = new Error(detail) as Error & { status?: number };
    err.status = res.status;
    throw err;
  }

  if (options.responseType === "blob") {
    return (await res.blob()) as T;
  }
  return (await res.json()) as T;
}

export const api = {
  get: <T = any>(path: string) => apiRequest<T>(path, { method: "GET" }),
  post: <T = any>(path: string, body?: unknown) =>
    apiRequest<T>(path, { method: "POST", body: JSON.stringify(body ?? {}) }),
  put: <T = any>(path: string, body: unknown) =>
    apiRequest<T>(path, { method: "PUT", body: JSON.stringify(body) }),
  patch: <T = any>(path: string, body: unknown) =>
    apiRequest<T>(path, { method: "PATCH", body: JSON.stringify(body) }),
  delete: <T = any>(path: string) => apiRequest<T>(path, { method: "DELETE" }),
  upload: <T = any>(path: string, formData: FormData) =>
    apiRequest<T>(path, { method: "POST", body: formData }),
  downloadBlob: (path: string, body: unknown = null, method: "POST" | "GET" = "POST") =>
    apiRequest<Blob>(path, {
      method,
      body: body ? JSON.stringify(body) : undefined,
      responseType: "blob",
    }),
};
