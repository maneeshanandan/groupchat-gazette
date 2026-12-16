"use client";

import Link from "next/link";
import { useParams, usePathname, useRouter } from "next/navigation";
import { useState, type ReactNode } from "react";

import { api } from "@/lib/api";
import { useAsync } from "@/lib/hooks";
import { SHOWCASE } from "@/lib/showcase";

import { ChatStateProvider } from "./chat-context";
import { EvidenceProvider } from "./evidence";
import { RecoveryPanel } from "./recovery";
import { Button, EmptyState, Skeleton, cx, formatDate, count } from "./ui";

const TABS = [
  { href: "", label: "Overview" },
  { href: "/people", label: "People" },
  { href: "/group", label: "Group" },
  { href: "/universe", label: "Universe" },
  { href: "/wrapped", label: "Wrapped" },
  { href: "/lore", label: "Lore" },
  { href: "/ask", label: "Ask AI" },
];

export function ShellSkeleton() {
  return (
    <div className="mx-auto max-w-6xl px-5 py-10">
      <Skeleton lines={3} />
    </div>
  );
}

export function ChatShell({ children }: { children: ReactNode }) {
  const { id } = useParams<{ id: string }>();
  const pathname = usePathname();
  const router = useRouter();
  const {
    data: chat,
    error,
    loading,
    reload,
  } = useAsync(() => api.getChat(id), [id]);
  const [deleting, setDeleting] = useState(false);
  const [recovering, setRecovering] = useState(false);

  const base = `/chat/${id}`;
  const remove = async () => {
    if (
      !window.confirm(
        "Delete this chat and everything generated from it? This can't be undone.",
      )
    )
      return;
    setDeleting(true);
    await api.deleteChat(id).catch(() => null);
    router.push("/");
  };

  return (
    <ChatStateProvider value={{ chat, failed: !loading && !chat, reload }}>
      <EvidenceProvider chatId={id}>
        {chat ? (
          <div className="border-b border-line bg-paper">
            <div className="mx-auto max-w-6xl px-5 pt-7">
              <div className="flex flex-wrap items-end justify-between gap-4">
                <div className="min-w-0">
                  <h1 className="truncate font-display text-[40px] leading-tight">
                    {chat.title}
                  </h1>
                  <p className="tabular mt-1 text-sm text-muted">
                    {chat.chat_type === "group" ? "Group chat" : "Direct chat"}{" "}
                    · {chat.participant_count} people ·{" "}
                    {count(chat.message_count, "message")} ·{" "}
                    {formatDate(chat.first_message_at)} –{" "}
                    {formatDate(chat.last_message_at)}
                  </p>
                  {chat.is_sample && (
                    <p className="mt-2 max-w-[70ch] text-sm text-ink-2">
                      Sample chat. The people and messages are invented. The
                      analyses are real Gemini output, generated ahead of time.
                    </p>
                  )}
                </div>
                {!SHOWCASE && <div className="flex items-center gap-3 font-mono text-[11.5px] text-muted">
                  <span>Auto-deletes {formatDate(chat.expires_at)}</span>
                  <Button
                    size="sm"
                    variant="secondary"
                    aria-expanded={recovering}
                    onClick={() => setRecovering((v) => !v)}
                  >
                    Recovery link
                  </Button>
                  <Button
                    size="sm"
                    variant="danger"
                    loading={deleting}
                    onClick={remove}
                  >
                    Delete chat
                  </Button>
                </div>}
              </div>
              {recovering && (
                <RecoveryPanel
                  chatId={chat.id}
                  expiresAt={chat.expires_at}
                  onClose={() => setRecovering(false)}
                />
              )}
              <nav
                aria-label="Chat sections"
                className="-mb-px mt-6 flex gap-1 overflow-x-auto"
              >
                {TABS.map((t) => {
                  const href = base + t.href;
                  const active =
                    t.href === ""
                      ? pathname === base
                      : pathname.startsWith(href);
                  return (
                    <Link
                      key={t.label}
                      href={href}
                      aria-current={active ? "page" : undefined}
                      className={cx(
                        "whitespace-nowrap border-b-2 px-3 pb-3 pt-1 font-mono text-[13px] transition-colors",
                        active
                          ? "border-ink font-medium text-ink"
                          : "border-transparent text-muted hover:text-ink",
                      )}
                    >
                      {t.label}
                    </Link>
                  );
                })}
              </nav>
            </div>
          </div>
        ) : loading ? (
          <ShellSkeleton />
        ) : (
          <div className="mx-auto max-w-6xl px-5 py-16">
            <EmptyState
              title={
                error?.status === 404
                  ? "This chat isn't available"
                  : "Couldn't load this chat"
              }
              action={
                <Link href="/" className="text-accent-ink underline">
                  Upload a chat
                </Link>
              }
            >
              {error?.status === 404
                ? "It may have been deleted, expired, or uploaded from a different browser. If you saved its recovery link, open that link here."
                : error?.message}
            </EmptyState>
          </div>
        )}
        {children}
      </EvidenceProvider>
    </ChatStateProvider>
  );
}
