"use client";

import { useEffect, useRef, useState } from "react";

import { ACCESS_REQUIRED_EVENT, ApiError, api } from "@/lib/api";

import { SHOWCASE } from "@/lib/showcase";

import { Button, Notice } from "./ui";

export function AccessGate() {
  const [locked, setLocked] = useState(false);
  const [code, setCode] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const input = useRef<HTMLInputElement>(null);

  useEffect(() => {
    let alive = true;
    api
      .accessStatus()
      .then((s) => alive && setLocked(s.required && !s.granted))
      .catch(() => null);
    const lock = () => setLocked(true);
    window.addEventListener(ACCESS_REQUIRED_EVENT, lock);
    return () => {
      alive = false;
      window.removeEventListener(ACCESS_REQUIRED_EVENT, lock);
    };
  }, []);

  useEffect(() => {
    if (locked) input.current?.focus();
  }, [locked]);

  if (SHOWCASE || !locked) return null;

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await api.enterAccess(code);
      window.location.reload();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Something went wrong. Please retry.");
      setBusy(false);
    }
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="access-title"
      className="fixed inset-0 z-50 flex items-center justify-center bg-paper/95 px-5 backdrop-blur-sm"
    >
      <form onSubmit={submit} className="w-full max-w-sm rounded-2xl border border-line bg-card p-7 shadow-sm">
        <p className="label-mono text-muted">Private edition</p>
        <h1 id="access-title" className="mt-1 font-display text-3xl">
          Groupchat Gazette
        </h1>
        <p className="mt-2 text-sm text-ink-2">Enter the access code you were given.</p>
        <label htmlFor="access-code" className="sr-only">
          Access code
        </label>
        <input
          ref={input}
          id="access-code"
          type="password"
          autoComplete="current-password"
          value={code}
          onChange={(e) => setCode(e.target.value)}
          maxLength={200}
          className="mt-5 h-11 w-full rounded-full border border-line bg-paper px-4 text-[15px]"
        />
        {error && (
          <div className="mt-3">
            <Notice tone="error">{error}</Notice>
          </div>
        )}
        <Button type="submit" className="mt-4 w-full" disabled={!code.trim()} loading={busy}>
          Enter
        </Button>
      </form>
    </div>
  );
}
