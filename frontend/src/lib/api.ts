// Thin typed client for the FastAPI backend (same-origin /api, proxied by Next.js rewrites).

import type {
  AnalysisRequest,
  Artifact,
  AskEntry,
  ChatStats,
  ChatSummary,
  ImageInfo,
  Job,
  Message,
  Meta,
} from "./types";
import { SHOWCASE, showcaseReply } from "./showcase";

export const ACCESS_REQUIRED_EVENT = "gg:access-required";

export type AccessStatus = { required: boolean; granted: boolean };

export class ApiError extends Error {
  constructor(
    public status: number,
    public code: string,
    message: string,
  ) {
    super(message);
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  if (SHOWCASE) {
    const { status, body } = await showcaseReply(path, init?.method ?? "GET");
    if (status >= 400) {
      const { error } = body as { error: { code: string; message: string } };
      throw new ApiError(status, error.code, error.message);
    }
    return body as T;
  }
  let res: Response;
  try {
    res = await fetch(path, { credentials: "same-origin", cache: "no-store", ...init });
  } catch {
    throw new ApiError(0, "network_error", "Can't reach the server. Check that the backend is running and try again.");
  }
  if (res.status === 204) return undefined as T;
  const body = await res.json().catch(() => null);
  if (!res.ok) {
    const err = body?.error;
    if (res.status === 401 && err?.code === "access_required" && typeof window !== "undefined") {
      window.dispatchEvent(new Event(ACCESS_REQUIRED_EVENT));
    }
    throw new ApiError(
      res.status,
      err?.code ?? "error",
      err?.message ?? (res.status >= 500 ? "The server ran into a problem. Please retry." : "Request failed."),
    );
  }
  return body as T;
}

const json = (body: unknown): RequestInit => ({
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});

export const api = {
  meta: () => request<Meta>("/api/meta"),
  health: () => request<{ status: string; ai_configured: boolean }>("/api/health"),
  accessStatus: () => request<AccessStatus>("/api/access"),
  enterAccess: (code: string) => request<AccessStatus>("/api/access", json({ code })),
  listChats: () => request<{ chats: ChatSummary[] }>("/api/chats"),
  getChat: (id: string) => request<ChatSummary>(`/api/chats/${id}`),
  uploadChat: (file: File, dateOrder?: string) => {
    const form = new FormData();
    form.append("file", file);
    form.append("consent", "true");
    if (dateOrder) form.append("date_order", dateOrder);
    return request<ChatSummary>("/api/chats", { method: "POST", body: form });
  },
  openSample: () => request<ChatSummary>("/api/chats/sample", { method: "POST" }),
  deleteChat: (id: string) => request<void>(`/api/chats/${id}`, { method: "DELETE" }),
  recoveryToken: (id: string) => request<{ token: string }>(`/api/chats/${id}/recovery`, { method: "POST" }),
  recover: (token: string) => request<{ chat_id: string }>("/api/recover", json({ token })),
  deleteSession: () => request<void>("/api/session", { method: "DELETE" }),
  stats: (id: string) => request<ChatStats>(`/api/chats/${id}/stats`),
  messages: (id: string, ids: string[]) =>
    request<{ messages: Message[] }>(`/api/chats/${id}/messages?ids=${encodeURIComponent(ids.join(","))}`),
  context: (id: string, around: string, radius = 4) =>
    request<{ messages: Message[] }>(`/api/chats/${id}/messages?around=${encodeURIComponent(around)}&radius=${radius}`),
  usage: (id: string) =>
    request<{ total_calls: number; total_cost_usd: number; models: { model_id: string; calls: number }[]; note: string }>(
      `/api/chats/${id}/usage`,
    ),
  startAnalysis: (id: string, body: AnalysisRequest) => request<{ job: Job }>(`/api/chats/${id}/analysis`, json(body)),
  job: (jobId: string) => request<{ job: Job }>(`/api/jobs/${jobId}`),
  artifact: <T>(id: string, kind: string, subject = "") =>
    request<Artifact<T>>(`/api/chats/${id}/artifacts/${kind}?subject=${encodeURIComponent(subject)}`),
  ask: (id: string, question: string) => request<{ entry: AskEntry }>(`/api/chats/${id}/ask`, json({ question })),
  askHistory: (id: string) => request<{ items: AskEntry[] }>(`/api/chats/${id}/ask`),
  startImage: (id: string, body: { universe_key: string; target: "portrait" | "poster" | "episode"; ref?: string }) =>
    request<{ job: Job }>(`/api/chats/${id}/images`, json(body)),
  images: (id: string, universeKey: string) =>
    request<{ images: ImageInfo[] }>(`/api/chats/${id}/images?universe_key=${encodeURIComponent(universeKey)}`),
  imageUrl: (id: string, imageId: string) => `/api/chats/${id}/images/${imageId}`,
};

export function universeKey(o: { universe: string; tone: string }, customHash?: string): string {
  return customHash ? `${o.universe}:${o.tone}:${customHash}` : `${o.universe}:${o.tone}`;
}

export async function sha256Prefix(text: string, length = 8): Promise<string> {
  const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
  return Array.from(new Uint8Array(digest))
    .map((b) => b.toString(16).padStart(2, "0"))
    .join("")
    .slice(0, length);
}
