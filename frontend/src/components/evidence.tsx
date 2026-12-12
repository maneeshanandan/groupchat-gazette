"use client";

import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from "react";

import { ApiError, api } from "@/lib/api";
import type { Message } from "@/lib/types";

import { Button, Notice, Skeleton, cx } from "./ui";

type Open = { title: string; ids: string[] } | null;
const Ctx = createContext<(title: string, ids: string[]) => void>(() => {});

export function EvidenceProvider({ chatId, children }: { chatId: string; children: ReactNode }) {
  const [open, setOpen] = useState<Open>(null);
  const show = useCallback((title: string, ids: string[]) => setOpen({ title, ids }), []);
  return (
    <Ctx.Provider value={show}>
      {children}
      {open && <EvidenceDrawer chatId={chatId} title={open.title} ids={open.ids} onClose={() => setOpen(null)} />}
    </Ctx.Provider>
  );
}

export function useEvidence() {
  return useContext(Ctx);
}

/** Small button that opens the cited messages. Renders nothing when there is no evidence. */
export function EvidenceButton({ ids, title, dark }: { ids: string[] | undefined; title: string; dark?: boolean }) {
  const show = useEvidence();
  if (!ids || ids.length === 0) return null;
  return (
    <button
      type="button"
      onClick={() => show(title, ids)}
      className={cx(
        "inline-flex h-6 items-center gap-1.5 rounded-full border px-2.5 text-xs transition-colors",
        dark
          ? "border-screen-line text-screen-muted hover:border-screen-muted hover:text-screen-ink"
          : "border-line text-ink-2 hover:border-ink/40 hover:text-ink",
      )}
      aria-label={`Show ${ids.length} supporting message${ids.length === 1 ? "" : "s"} for: ${title}`}
    >
      <svg width="11" height="11" viewBox="0 0 16 16" aria-hidden fill="none" stroke="currentColor" strokeWidth="1.6">
        <path d="M2 3.5h12v7H6l-3.5 3v-3H2z" strokeLinejoin="round" />
      </svg>
      {ids.length} {ids.length === 1 ? "message" : "messages"}
    </button>
  );
}

function MessageRow({ m, highlight }: { m: Message; highlight?: boolean }) {
  const ts = new Date(m.timestamp);
  return (
    <li className={cx("rounded-lg px-3 py-2.5", highlight ? "bg-accent-soft/60" : "")}>
      <div className="mb-0.5 flex items-baseline justify-between gap-3 text-xs text-muted">
        <span className="font-medium text-ink-2">{m.is_system ? "System notice" : m.sender_name}</span>
        <time dateTime={m.timestamp} className="tabular shrink-0">
          {ts.toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" })} ·{" "}
          {ts.toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" })}
        </time>
      </div>
      <p className="whitespace-pre-wrap break-words text-[15px] leading-relaxed">
        {m.type === "text" || m.type === "poll" ? (
          m.text
        ) : (
          <span className="italic text-muted">
            {m.type === "media" ? `Attachment${m.media_kind ? ` (${m.media_kind})` : ""}` : m.type === "deleted" ? "Deleted message" : m.type}
            {m.text ? ` — ${m.text}` : ""}
          </span>
        )}
      </p>
    </li>
  );
}

function EvidenceDrawer({ chatId, title, ids, onClose }: { chatId: string; title: string; ids: string[]; onClose: () => void }) {
  const [messages, setMessages] = useState<Message[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [context, setContext] = useState<{ around: string; messages: Message[] } | null>(null);
  const closeRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    closeRef.current?.focus();
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  useEffect(() => {
    api
      .messages(chatId, ids)
      .then((r) => setMessages(r.messages))
      .catch((e: ApiError) => setError(e.message));
  }, [chatId, ids]);

  const showContext = async (id: string) => {
    try {
      const r = await api.context(chatId, id, 5);
      setContext({ around: id, messages: r.messages });
    } catch (e) {
      setError((e as ApiError).message);
    }
  };

  return (
    <div className="fixed inset-0 z-40 flex justify-end" role="dialog" aria-modal="true" aria-labelledby="evidence-title">
      <button aria-label="Close evidence" className="absolute inset-0 bg-ink/30" onClick={onClose} />
      <aside className="relative flex h-full w-full max-w-md flex-col bg-paper shadow-2xl">
        <div className="flex items-start justify-between gap-4 border-b border-line px-5 py-4">
          <div>
            <p className="text-xs font-medium uppercase tracking-[0.14em] text-muted">Evidence from your chat</p>
            <h2 id="evidence-title" className="mt-1 font-display text-xl leading-snug">
              {title}
            </h2>
          </div>
          <Button ref={closeRef} variant="ghost" size="sm" onClick={onClose}>
            Close
          </Button>
        </div>
        <div className="flex-1 overflow-y-auto px-3 py-3">
          {error && <Notice tone="error">{error}</Notice>}
          {!messages && !error && <Skeleton lines={5} className="px-3 py-2" />}
          {context ? (
            <>
              <button className="mb-2 px-3 text-sm text-accent-ink hover:underline" onClick={() => setContext(null)}>
                ← Back to cited messages
              </button>
              <ul className="space-y-1">
                {context.messages.map((m) => (
                  <MessageRow key={m.id} m={m} highlight={m.id === context.around} />
                ))}
              </ul>
            </>
          ) : (
            messages && (
              <ul className="space-y-1">
                {messages.map((m) => (
                  <div key={m.id}>
                    <MessageRow m={m} />
                    <button className="ml-3 text-xs text-muted hover:text-ink hover:underline" onClick={() => showContext(m.id)}>
                      Show surrounding conversation
                    </button>
                  </div>
                ))}
                {messages.length === 0 && <p className="px-3 text-sm text-muted">These messages are no longer available.</p>}
              </ul>
            )
          )}
        </div>
        <p className="border-t border-line px-5 py-3 text-xs text-muted">
          Only you can see this. Messages are shown exactly as exported.
        </p>
      </aside>
    </div>
  );
}
