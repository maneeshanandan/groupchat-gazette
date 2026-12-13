"use client";

import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";

import { ApiError, api } from "@/lib/api";

import { Button, Notice, Spinner, formatDate } from "./ui";

/** Accepts a whole recovery link, a "#token" fragment or the bare token. */
export function tokenFrom(input: string): string {
  const s = input.trim();
  const hash = s.lastIndexOf("#");
  return hash >= 0 ? s.slice(hash + 1).trim() : s;
}

/** Owner-only panel under the chat header: shows the chat's recovery link with a copy button. */
export function RecoveryPanel({
  chatId,
  expiresAt,
  onClose,
}: {
  chatId: string;
  expiresAt: string;
  onClose: () => void;
}) {
  const [link, setLink] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);
  const field = useRef<HTMLInputElement>(null);

  useEffect(() => {
    let alive = true;
    api
      .recoveryToken(chatId)
      .then(
        ({ token }) =>
          alive && setLink(`${window.location.origin}/recover#${token}`),
      )
      .catch(
        (e) =>
          alive &&
          setError(
            e instanceof ApiError
              ? e.message
              : "Couldn't make the link. Please retry.",
          ),
      );
    return () => {
      alive = false;
    };
  }, [chatId]);

  const copy = async () => {
    if (!link) return;
    try {
      await navigator.clipboard.writeText(link);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1800);
    } catch {
      field.current?.select();
    }
  };

  return (
    <section
      aria-labelledby="recovery-title"
      className="mt-5 rounded-lg border border-line bg-card px-5 py-4"
    >
      <div className="flex items-start justify-between gap-4">
        <div className="max-w-2xl">
          <h2 id="recovery-title" className="font-display text-xl">
            Recovery link
          </h2>
          <p className="mt-1 text-[15px] leading-relaxed text-ink-2">
            Chats belong to the browser that uploaded them. Open this link in
            another browser, or after the site moves to a new address, to bring
            the chat there. Whoever opens it takes the chat over, so keep it to
            yourself. It stops working when the chat auto-deletes on{" "}
            {formatDate(expiresAt)}.
          </p>
        </div>
        <Button
          size="sm"
          variant="ghost"
          onClick={onClose}
          aria-label="Close recovery link"
        >
          Close
        </Button>
      </div>
      {error ? (
        <div className="mt-3">
          <Notice tone="error">{error}</Notice>
        </div>
      ) : (
        <div className="mt-3 flex flex-wrap items-center gap-2">
          <input
            ref={field}
            readOnly
            value={link ?? ""}
            placeholder="Making the link…"
            aria-label="Recovery link"
            onFocus={(e) => e.currentTarget.select()}
            className="h-9 min-w-0 flex-1 rounded-md border border-line bg-paper px-3 font-mono text-[12.5px] text-ink-2"
          />
          <Button size="sm" onClick={copy} disabled={!link} aria-live="polite">
            {link ? copied ? "Copied" : "Copy link" : <Spinner />}
          </Button>
        </div>
      )}
      <p className="mt-2 font-mono text-[11.5px] text-muted">
        If the address has changed, open /recover on the new address and paste
        the link there.
      </p>
    </section>
  );
}

type RecoverState =
  { kind: "idle" } | { kind: "working" } | { kind: "failed"; message: string };

/** The /recover page: claims a chat from the link's fragment, or from a pasted link. */
export function RecoverChat() {
  const router = useRouter();
  const [state, setState] = useState<RecoverState>({ kind: "idle" });
  const [input, setInput] = useState("");

  const claim = async (token: string) => {
    setState({ kind: "working" });
    try {
      const { chat_id } = await api.recover(token);
      router.replace(`/chat/${chat_id}`); // replaces the /recover#token history entry
    } catch (e) {
      // Keep the fragment only while the access-code prompt is up: entering the code reloads this page.
      if (!(e instanceof ApiError && e.code === "access_required")) {
        window.history.replaceState(null, "", window.location.pathname);
      }
      const message =
        e instanceof ApiError && (e.status === 404 || e.status === 422)
          ? "This recovery link isn't valid, or the chat has already auto-deleted."
          : e instanceof ApiError
            ? e.message
            : "Something went wrong. Please retry.";
      setState({ kind: "failed", message });
    }
  };

  useEffect(() => {
    const token = tokenFrom(window.location.hash);
    if (token) queueMicrotask(() => void claim(token));
    // eslint-disable-next-line react-hooks/exhaustive-deps -- runs once, on arrival from a link
  }, []);

  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    const token = tokenFrom(input);
    if (token) void claim(token);
  };

  return (
    <article className="mx-auto max-w-xl px-5 py-16">
      <h1 className="font-display text-5xl">Recover a chat</h1>
      <p className="mt-4 text-lg leading-relaxed text-ink-2">
        Paste the recovery link you copied from the chat. The chat moves to this
        browser, along with everything already generated for it.
      </p>
      {state.kind === "working" ? (
        <p
          role="status"
          className="mt-8 flex items-center gap-2 font-mono text-[13px] text-muted"
        >
          <Spinner /> Recovering the chat…
        </p>
      ) : (
        <form onSubmit={submit} className="mt-8 space-y-3">
          {state.kind === "failed" && (
            <Notice tone="error">{state.message}</Notice>
          )}
          <label
            htmlFor="recovery-input"
            className="label-mono block text-muted"
          >
            Recovery link
          </label>
          <div className="flex flex-wrap gap-2">
            <input
              id="recovery-input"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              autoComplete="off"
              spellCheck={false}
              placeholder="https://…/recover#…"
              className="h-10 min-w-0 flex-1 rounded-md border border-line bg-card px-3 font-mono text-[13px]"
            />
            <Button type="submit" disabled={!tokenFrom(input)}>
              Recover chat
            </Button>
          </div>
        </form>
      )}
    </article>
  );
}
