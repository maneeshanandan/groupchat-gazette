"use client";

import { createContext, useContext, useMemo, type ReactNode } from "react";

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

const AVATAR_TINTS = ["#e9d8c4", "#d9e2d3", "#dcd6ea", "#f0d5cc", "#d3e0e6", "#ece0b8", "#e6d3df", "#d6dccb"];

export function Avatar({ participant, size = 36 }: { participant: Participant; size?: number }) {
  const n = Number(participant.ref.slice(1)) - 1;
  return (
    <span
      aria-hidden
      className="inline-flex shrink-0 items-center justify-center rounded-full font-medium text-ink"
      style={{ width: size, height: size, background: AVATAR_TINTS[n % AVATAR_TINTS.length], fontSize: size * 0.36 }}
    >
      {initials(participant.name)}
    </span>
  );
}
