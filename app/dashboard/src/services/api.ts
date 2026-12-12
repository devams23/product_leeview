import type { HistoryPage } from "../types";
import type { RawSession } from "../lib/normalise";

// Empty by default: the dashboard is served by the LeeView server itself, so /api is same-origin.
// In development Vite proxies /api to localhost:8000 (vite.config.ts).
const BACKEND_URL = ((import.meta.env.VITE_BACKEND_URL as string | undefined) ?? "").replace(/\/$/, "");

export type Provider = "nvidia_nim" | "openrouter" | "openai_compatible" | "deepgram";

export interface KeyStatus {
  saved: boolean;
  /** The last four characters, e.g. "…a1b2". The key itself is never sent back. */
  hint: string | null;
  updated_at: string | null;
}

export interface KeysResponse {
  /** True when the server fills keys you have not saved with its own. */
  server_keys_allowed: boolean;
  keys: Record<Provider, KeyStatus>;
}

export interface ProviderSettings {
  base_url: string;
  model: string;
}

export interface HistoryQuery {
  search: string;
  difficulty: string | null;
  status: string | null;
  sort: string;
  limit: number;
  offset: number;
  timezone: string;
}

export class ApiError extends Error {
  constructor(message: string, readonly status: number) {
    super(message);
    this.name = "ApiError";
  }
}

/** Calls the LeeView server. Local installs have one user and no sign-in, so no token is sent. */
async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${BACKEND_URL}/api${path}`, {
      ...init,
      headers: { ...init.headers, "Content-Type": "application/json" },
    });
  } catch {
    throw new ApiError("Could not reach the LeeView server. Is it running?", 0);
  }
  const body = await res.json().catch(() => null);
  if (!res.ok) throw new ApiError(errorMessage(body, res.status), res.status);
  return body as T;
}

function errorMessage(body: unknown, status: number): string {
  const detail = (body as { detail?: unknown } | null)?.detail;
  if (typeof detail === "string") return detail;
  if (detail && typeof detail === "object" && typeof (detail as { message?: unknown }).message === "string") {
    return (detail as { message: string }).message;
  }
  // FastAPI validation errors: [{msg: "..."}]
  if (Array.isArray(detail) && typeof detail[0]?.msg === "string") return detail[0].msg.replace(/^Value error, /, "");
  return status >= 500 ? "The LeeView server had a problem" : "That request was not accepted";
}

export const api = {
  get: <T>(path: string) => request<T>(path),
};

export const keysApi = {
  list: () => request<KeysResponse>("/me/keys"),
  // Save and remove answer with the updated statuses only.
  save: (provider: Provider, key: string) =>
    request<Pick<KeysResponse, "keys">>(`/me/keys/${provider}`, { method: "PUT", body: JSON.stringify({ key }) }),
  remove: (provider: Provider) => request<Pick<KeysResponse, "keys">>(`/me/keys/${provider}`, { method: "DELETE" }),
  getSettings: (provider: "openai_compatible") =>
    request<{ settings: ProviderSettings }>(`/me/providers/${provider}`),
  saveSettings: (provider: "openai_compatible", settings: ProviderSettings) =>
    request<{ settings: ProviderSettings }>(`/me/providers/${provider}`, {
      method: "PUT",
      body: JSON.stringify(settings),
    }),
};

export const sessionsApi = {
  /** Every session with its debrief: the Overview and Analytics data. */
  all: () => request<{ sessions: RawSession[] }>("/sessions/all").then((r) => r.sessions),
  /** One session with its debrief, transcript and code snapshots. */
  get: (id: string) => request<RawSession>(`/sessions/${encodeURIComponent(id)}`),
  history: (q: HistoryQuery) => {
    const params = new URLSearchParams({
      search: q.search,
      sort: q.sort,
      limit: String(q.limit),
      offset: String(q.offset),
      timezone: q.timezone,
    });
    if (q.difficulty) params.set("difficulty", q.difficulty);
    if (q.status) params.set("status", q.status);
    return request<HistoryPage>(`/sessions?${params}`);
  },
};
