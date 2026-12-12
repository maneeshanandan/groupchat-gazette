"use client";

import { createContext, useContext, useMemo, type ReactNode, type CSSProperties } from "react";

import type { ChatSummary, Participant } from "@/lib/types";

import { Skeleton } from "./ui";

type ChatCtx = {
  chat: ChatSummary;
  byRef: Record<string, Participant>;
  byId: Record<string, Participant>;
  nameOfRef: (ref: string | null | undefined) => string;
  reload: () => void;
};

const Ctx = createContext<ChatCtx | null>(null);

export function ChatProvider({ chat, reload, children }: { chat: ChatSummary; reload: () => void; children: ReactNode }) {
  const value = useMemo<ChatCtx>(() => {
    const byRef = Object.fromEntries(chat.participants.map((p) => [p.ref, p]));
    const byId = Object.fromEntries(chat.participants.map((p) => [p.id, p]));
    return {
      chat,
      byRef,
      byId,
      nameOfRef: (ref) => (ref && byRef[ref]?.name) || "Someone",
      reload,
    };
  }, [chat, reload]);
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

type ChatState = { chat: ChatSummary | null; failed: boolean; reload: () => void };

const StateCtx = createContext<ChatState | null>(null);

export function ChatStateProvider({ value, children }: { value: ChatState; children: ReactNode }) {
  return <StateCtx.Provider value={value}>{children}</StateCtx.Provider>;
}

export function ChatGate({ children }: { children: ReactNode }) {
  const state = useContext(StateCtx);
  if (!state) throw new Error("ChatGate must be used inside ChatStateProvider");
  if (!state.chat) {
    return state.failed ? null : (
      <div className="mx-auto max-w-6xl px-5 py-10">
        <Skeleton lines={4} />
      </div>
    );
  }
  return (
    <ChatProvider chat={state.chat} reload={state.reload}>
      {children}
    </ChatProvider>
  );
}

export function useChat(): ChatCtx {
  const ctx = useContext(Ctx);
  if (!ctx) throw new Error("useChat must be used inside ChatProvider");
  return ctx;
}

export function initials(name: string) {
  const letters = name
    .replace(/[^\p{L}\p{N} ]/gu, "")
    .trim()
    .split(/\s+/)
    .map((w) => w[0])
    .join("");
  return (letters || name.slice(0, 1) || "?").slice(0, 2).toUpperCase();
}

/** Riso plate colours. Each person keeps one colour everywhere, chosen by roster position. */
const AVATAR_PLATES = ["var(--riso-blue)", "var(--accent)", "var(--riso-yellow)"];
/**
 * An irregular order in which no two neighbours share a colour along a row or down a column of the
 * three-column people grid, so the colours look scattered rather than striped.
 */
const AVATAR_ORDER = [0, 1, 2, 1, 0, 1, 0, 2, 0, 2, 0, 1];

export function Avatar({ participant, size = 36 }: { participant: Participant; size?: number }) {
  const n = Number(participant.ref.slice(1)) - 1;
  return (
    <span
      aria-hidden
      className="avatar relative inline-flex shrink-0"
      style={{ width: size, height: size, "--plate-off": `${Math.max(2, Math.round(size * 0.08))}px` } as CSSProperties}
    >
      <span
        className="avatar-plate absolute inset-0 rounded-full"
        style={{ background: AVATAR_PLATES[AVATAR_ORDER[n % AVATAR_ORDER.length]] }}
      />
      <span
        className="relative inline-flex h-full w-full items-center justify-center rounded-full border-[1.25px] border-ink bg-paper font-display text-ink"
        style={{ fontSize: size * 0.4 }}
      >
        {initials(participant.name)}
      </span>
    </span>
  );
}
