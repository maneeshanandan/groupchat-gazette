"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { ApiError, api } from "./api";
import type { AnalysisRequest, Artifact, Job } from "./types";

export type LoadState = "loading" | "ready" | "missing" | "error";

type Loaded<T> = { key: string; artifact: Artifact<T> | null; state: LoadState; error: ApiError | null };

export function useArtifact<T>(chatId: string, kind: string, subject = "", enabled = true) {
  const [nonce, setNonce] = useState(0);
  const key = `${chatId}|${kind}|${subject}|${nonce}`;
  const [loaded, setLoaded] = useState<Loaded<T> | null>(null);

  useEffect(() => {
    if (!enabled) return;
    let cancelled = false;
    api
      .artifact<T>(chatId, kind, subject)
      .then((a) => !cancelled && setLoaded({ key, artifact: a, state: "ready", error: null }))
      .catch((e: ApiError) => {
        if (cancelled) return;
        const missing = e.status === 404 && e.code === "not_generated";
        setLoaded({ key, artifact: null, state: missing ? "missing" : "error", error: missing ? null : e });
      });
    return () => {
      cancelled = true;
    };
  }, [chatId, kind, subject, enabled, key]);

  const reload = useCallback(() => setNonce((n) => n + 1), []);
  const fresh = loaded && loaded.key === key ? loaded : null;
  // While reloading the same artifact, keep showing the previous result instead of flashing a skeleton.
  const sameTarget = loaded?.key.split("|").slice(0, 3).join("|") === key.split("|").slice(0, 3).join("|");
  const shown = fresh ?? (sameTarget && loaded?.state === "ready" ? loaded : null);
  return {
    artifact: shown?.artifact ?? null,
    state: (shown?.state ?? "loading") as LoadState,
    error: shown?.error ?? null,
    reload,
  };
}

/** Start a backend job and follow its real progress until it finishes. */
export function useJob(onSuccess?: (job: Job) => void) {
  const [job, setJob] = useState<Job | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const successRef = useRef(onSuccess);
  useEffect(() => {
    successRef.current = onSuccess;
  }, [onSuccess]);
  useEffect(() => () => {
    if (timer.current) clearTimeout(timer.current);
  }, []);

  const follow = useCallback((jobId: string) => {
    const poll = async () => {
      try {
        const { job: j } = await api.job(jobId);
        setJob(j);
        if (j.status === "succeeded") {
          successRef.current?.(j);
          return;
        }
        if (j.status === "failed") return;
      } catch (e) {
        setError(e as ApiError);
        return;
      }
      timer.current = setTimeout(poll, 900);
    };
    poll();
  }, []);

  const start = useCallback(
    async (starter: () => Promise<{ job: Job }>) => {
      setError(null);
      try {
        const { job: j } = await starter();
        setJob(j);
        follow(j.id);
      } catch (e) {
        setError(e as ApiError);
        setJob(null);
      }
    },
    [follow],
  );

  const running = job !== null && (job.status === "queued" || job.status === "running");
  const failed = job?.status === "failed" ? job : null;
  const reset = useCallback(() => {
    setJob(null);
    setError(null);
  }, []);
  return { job, running, failed, error, start, reset };
}

export function useAnalysis<T>(chatId: string, kind: string, subject: string, request: AnalysisRequest, enabled = true) {
  const art = useArtifact<T>(chatId, kind, subject, enabled);
  const { reload } = art;
  const job = useJob(() => reload());
  const requestKey = JSON.stringify(request);
  const { start } = job;
  const run = useCallback(
    (overrides?: Partial<AnalysisRequest>) =>
      start(() => api.startAnalysis(chatId, { ...(JSON.parse(requestKey) as AnalysisRequest), ...overrides })),
    [chatId, requestKey, start],
  );
  return { ...art, job, run };
}

export function useAsync<T>(fn: () => Promise<T>, deps: unknown[]) {
  const [nonce, setNonce] = useState(0);
  const depsKey = JSON.stringify(deps);
  const key = `${depsKey}#${nonce}`;
  const [result, setResult] = useState<{ key: string; depsKey: string; data: T | null; error: ApiError | null } | null>(
    null,
  );
  const fnRef = useRef(fn);
  useEffect(() => {
    fnRef.current = fn;
  });
  useEffect(() => {
    let cancelled = false;
    fnRef
      .current()
      .then((d) => !cancelled && setResult({ key, depsKey, data: d, error: null }))
      .catch((e) => !cancelled && setResult({ key, depsKey, data: null, error: e as ApiError }));
    return () => {
      cancelled = true;
    };
  }, [key, depsKey]);
  const reload = useCallback(() => setNonce((n) => n + 1), []);
  // A reload of the same inputs keeps the previous data visible; new inputs never show stale data.
  const usable = result && result.depsKey === depsKey ? result : null;
  return {
    data: usable?.data ?? null,
    error: usable?.key === key ? usable.error : null,
    loading: result?.key !== key,
    reload,
  };
}
