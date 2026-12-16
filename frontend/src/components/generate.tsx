"use client";

import { useState, type ReactNode } from "react";

import type { ApiError } from "@/lib/api";
import type { LoadState } from "@/lib/hooks";
import { SHOWCASE } from "@/lib/showcase";
import type { Artifact, Job, QAReport } from "@/lib/types";

import { Figure } from "./glyphs";
import { Button, Notice, Skeleton, cx } from "./ui";

export function JobProgress({ job, dark }: { job: Job; dark?: boolean }) {
  const pct = job.progress_total > 0 ? Math.min(100, Math.round((job.progress_done / job.progress_total) * 100)) : 0;
  return (
    <div role="status" aria-live="polite" className="w-full max-w-md">
      <div className="mb-2 flex items-baseline justify-between gap-4 text-sm">
        <span className={cx("font-mono text-[13px]", dark ? "text-screen-ink" : "text-ink")}>
          {job.progress_label || "Working"}…
        </span>
        {job.progress_total > 0 && (
          <span className={cx("tabular text-xs", dark ? "text-screen-muted" : "text-muted")}>
            step {Math.min(job.progress_done + 1, job.progress_total)} of {job.progress_total}
          </span>
        )}
      </div>
      <div
        className={cx("dotbar", dark ? "text-screen-ink" : "text-ink")}
        role="progressbar"
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={pct}
      >
        <div className="dotbar-fill" style={{ width: `${Math.max(3, pct)}%` }} />
      </div>
      <p className={cx("mt-3 text-[13px]", dark ? "text-screen-muted" : "text-muted")}>
        Progress reflects real AI calls. Long chats take a few minutes — you can leave this page and come back.
      </p>
    </div>
  );
}

const FRIENDLY: Record<string, string> = {
  ai_not_configured: "AI analysis isn't set up on this server yet (missing Gemini API key).",
  ai_auth_failed: "Gemini rejected the API key configured on the server.",
  ai_quota_exceeded: "The Gemini quota is used up for now. Try again later.",
  ai_rate_limited: "Gemini is rate-limiting requests. Try again in a minute.",
  interrupted: "The server restarted while this was running.",
};

export function JobError({
  code,
  message,
  onRetry,
  dark,
}: {
  code?: string | null;
  message?: string | null;
  onRetry?: () => void;
  dark?: boolean;
}) {
  return (
    <div
      className={cx(
        "rounded-lg border px-4 py-3 text-sm",
        dark ? "border-screen-line text-screen-ink" : "border-bad/30 bg-[#fbeae7]",
      )}
      role="alert"
    >
      <p className="font-medium">Couldn&apos;t finish this</p>
      <p className={dark ? "text-screen-muted" : "text-ink-2"}>
        {(code && FRIENDLY[code]) || message || "Something went wrong."}
      </p>
      {onRetry && code !== "ai_not_configured" && (
        <Button size="sm" variant={dark ? "screen" : "secondary"} className="mt-3" onClick={onRetry}>
          Try again
        </Button>
      )}
    </div>
  );
}

export function QASummary({ qa, dark }: { qa?: QAReport; dark?: boolean }) {
  const [open, setOpen] = useState(false);
  if (!qa) return null;
  const removed = qa.items_removed;
  const flagged = qa.items_flagged;
  return (
    <div className={cx("text-xs", dark ? "text-screen-muted" : "text-muted")}>
      <button
        className="inline-flex items-center gap-1.5 hover:underline"
        onClick={() => setOpen((o) => !o)}
        aria-expanded={open}
      >
        <svg width="12" height="12" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden>
          <path d="M3 8.5l3 3 7-7" />
        </svg>
        Verified against your messages
        {qa.items_checked > 0 && ` · ${qa.items_checked} checked`}
        {removed > 0 && ` · ${removed} removed`}
        {flagged > 0 && ` · ${flagged} flagged`}
        {!qa.ai_reviewed && qa.ai_review_error && " · AI review unavailable (code checks applied)"}
      </button>
      {open && (
        <ul className="mt-2 space-y-1">
          {qa.invalid_message_ids_removed > 0 && (
            <li>{qa.invalid_message_ids_removed} invalid message citations were dropped automatically.</li>
          )}
          {qa.issues.length === 0 && <li>No problems found.</li>}
          {qa.issues.map((i, n) => (
            <li key={n}>
              <span className="font-medium">{i.verdict.replace("_", " ").toLowerCase()}</span> ({i.action},{" "}
              {i.source === "python" ? "code check" : "AI review"}): {i.reason}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

type Analysis<T> = {
  artifact: Artifact<T> | null;
  state: LoadState;
  error: ApiError | null;
  job: { job: Job | null; running: boolean; failed: Job | null; error: ApiError | null };
  run: (o?: { force?: boolean }) => void;
};

/**
 * Standard lifecycle for an AI-generated section: load existing result → offer generation → show real progress →
 * render result with verification summary and a regenerate action. Nothing is generated without a click.
 */
export function AnalysisPanel<T>({
  analysis,
  title,
  description,
  cta,
  children,
  dark,
  hideRegenerate,
  regenerateLabel = "Regenerate",
  figure,
}: {
  analysis: Analysis<T>;
  title: string;
  description: ReactNode;
  cta: string;
  children: (artifact: Artifact<T>) => ReactNode;
  dark?: boolean;
  hideRegenerate?: boolean;
  regenerateLabel?: string;
  /** A drawing of what this section will produce, shown before it exists. */
  figure?: { caption: string; drawing: ReactNode };
}) {
  const { artifact, state, error, job, run } = analysis;
  if (job.running && job.job) {
    return (
      <div className={cx("flex justify-center rounded-xl px-6 py-12", dark ? "bg-screen-2" : "border border-line bg-card")}>
        <JobProgress job={job.job} dark={dark} />
      </div>
    );
  }
  const failure = job.failed || job.error;
  if (state === "loading") return <Skeleton lines={5} />;
  if (state === "error")
    return (
      <Notice tone="error" title="Couldn't load this">
        {error?.message}
      </Notice>
    );
  if (SHOWCASE && !artifact) {
    return (
      <p className={cx("rounded-xl px-6 py-10 text-center", dark ? "bg-screen-2 text-screen-muted" : "border border-dashed border-line text-ink-2")}>
        This one isn&apos;t part of the demo. The full app writes it on request.
      </p>
    );
  }
  if (state === "missing" || !artifact) {
    return (
      <div
        className={cx(
          "rounded-xl px-6 py-10 text-center",
          dark ? "bg-screen-2 text-screen-ink" : "border border-dashed border-line",
        )}
      >
        {figure && (
          <Figure caption={figure.caption} dark={dark} className="mx-auto mb-7 aspect-[5/3] w-full max-w-[300px] px-7 py-4">
            {figure.drawing}
          </Figure>
        )}
        <p className="font-display text-[28px] leading-tight">{title}</p>
        <div className={cx("mx-auto mt-2 max-w-lg text-sm", dark ? "text-screen-muted" : "text-ink-2")}>{description}</div>
        {failure && (
          <div className="mx-auto mt-5 max-w-md text-left">
            <JobError
              dark={dark}
              code={job.failed?.error_code ?? job.error?.code}
              message={job.failed?.error_message ?? job.error?.message}
            />
          </div>
        )}
        <Button className="mt-6" variant={dark ? "screen" : "primary"} onClick={() => run()}>
          {failure ? "Try again" : cta}
        </Button>
      </div>
    );
  }
  return (
    <div>
      {children(artifact)}
      <div
        className={cx(
          "mt-6 flex flex-wrap items-center justify-between gap-3 border-t pt-4",
          dark ? "border-screen-line" : "border-line",
        )}
      >
        <QASummary qa={artifact.qa} dark={dark} />
        <div className="flex items-center gap-3">
          <span className={cx("text-xs", dark ? "text-screen-muted" : "text-muted")}>
            Generated {new Date(artifact.created_at).toLocaleString("en-GB", { dateStyle: "medium", timeStyle: "short" })}
          </span>
          {!hideRegenerate && !SHOWCASE && (
            <Button size="sm" variant={dark ? "screen" : "secondary"} onClick={() => run({ force: true })}>
              {regenerateLabel}
            </Button>
          )}
        </div>
      </div>
      {failure && (
        <div className="mt-3">
          <JobError
            dark={dark}
            code={job.failed?.error_code ?? job.error?.code}
            message={job.failed?.error_message ?? job.error?.message}
          />
        </div>
      )}
    </div>
  );
}
