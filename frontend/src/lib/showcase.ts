// The showcase is a static build (NEXT_PUBLIC_SHOWCASE=1) that shows only the built-in sample chat. It has no
// server: reads are answered from showcase/data.json, which holds the real API's responses for that chat
// (backend/scripts/export_showcase.py). Anything that would need a server fails with a clear message.

import type { Message } from "./types";

export const SHOWCASE = process.env.NEXT_PUBLIC_SHOWCASE === "1";
export const SHOWCASE_CHAT_ID = "sample";

type Reply = { status: number; body: unknown };

const fail = (status: number, code: string, message: string): Reply => ({ status, body: { error: { code, message } } });

export async function showcaseReply(path: string, method: string): Promise<Reply> {
  const { default: data } = await import("../../showcase/data.json");
  const url = new URL(path, "http://showcase.local");
  const ok = (body: unknown): Reply => ({ status: 200, body });
  if (url.pathname === "/api/chats/sample" && method === "POST") return ok(data.chat);
  if (method !== "GET") return fail(403, "showcase", "This demo is read-only. The full app can do this.");

  const base = `/api/chats/${SHOWCASE_CHAT_ID}`;
  if (url.pathname === "/api/meta") return ok(data.meta);
  if (url.pathname === "/api/access") return ok({ required: false, granted: true });
  if (url.pathname === "/api/chats") return ok({ chats: [] });
  if (url.pathname === base) return ok(data.chat);
  if (url.pathname === `${base}/stats`) return ok(data.stats);
  if (url.pathname === `${base}/usage`) return ok(data.usage);
  if (url.pathname === `${base}/ask`) return ok(data.ask);
  if (url.pathname === `${base}/images`) return ok({ images: [] });
  if (url.pathname === `${base}/messages`) {
    const all = data.messages as Message[];
    const around = url.searchParams.get("around");
    if (around) {
      const i = all.findIndex((m) => m.id === around);
      const radius = Number(url.searchParams.get("radius") ?? 4);
      return ok({ messages: i < 0 ? [] : all.slice(Math.max(0, i - radius), i + radius + 1) });
    }
    const byId = new Map(all.map((m) => [m.id, m]));
    const ids = (url.searchParams.get("ids") ?? "").split(",");
    return ok({ messages: ids.flatMap((id) => byId.get(id) ?? []) });
  }
  if (url.pathname.startsWith(`${base}/artifacts/`)) {
    const key = `${url.pathname.split("/").pop()}|${url.searchParams.get("subject") ?? ""}`;
    const found = (data.artifacts as Record<string, unknown>)[key];
    return found ? ok(found) : fail(404, "not_generated", "This isn't part of the sample.");
  }
  return fail(404, "not_found", "This isn't part of the demo.");
}
