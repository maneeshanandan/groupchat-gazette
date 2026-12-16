"use client";

import { useState } from "react";

import { ApiError, api } from "@/lib/api";
import { useAsync } from "@/lib/hooks";
import { SHOWCASE } from "@/lib/showcase";
import type { AskEntry } from "@/lib/types";

import { useChat } from "../chat-context";
import { EvidenceButton } from "../evidence";
import { JobError } from "../generate";
import { AskDrawing, Figure } from "../glyphs";
import { Button, Notice, Skeleton, Spinner, cx, count } from "../ui";

const SUGGESTIONS = [
  "What are the most recurring topics?",
  "What are our funniest running jokes?",
  "Which topics start the longest discussions?",
  "What are some of our most memorable conversations?",
  "How has the chat changed over time?",
  "What is this group's most recognisable behaviour?",
];

const CONFIDENCE = { low: "Low confidence", medium: "Medium confidence", high: "High confidence" } as const;

function AnswerCard({ e }: { e: AskEntry }) {
  return (
    <li className="space-y-3">
      <p className="ml-auto w-fit max-w-[85%] rounded-2xl rounded-br-md bg-ink px-4 py-2.5 text-paper">{e.question}</p>
      <div className="max-w-[92%] rounded-2xl rounded-bl-md border border-line bg-card px-5 py-4">
        <p className="whitespace-pre-line leading-relaxed">{e.answer.answer}</p>
        <div className="mt-3 flex flex-wrap items-center gap-3 text-xs text-muted">
          <EvidenceButton ids={e.answer.message_ids} title={e.question} />
          <span className={cx(e.answer.confidence === "low" && "text-warn")}>{CONFIDENCE[e.answer.confidence]}</span>
          <span>· searched {count(e.retrieved_count, "relevant message")}</span>
          {e.answer.insufficient_evidence && <span className="text-warn">· not enough evidence in the chat</span>}
        </div>
      </div>
    </li>
  );
}

export function AskSection() {
  const { chat } = useChat();
  const history = useAsync(() => api.askHistory(chat.id), [chat.id]);
  const [question, setQuestion] = useState("");
  const [pending, setPending] = useState<string | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [items, setItems] = useState<AskEntry[] | null>(null);
  const list = items ?? history.data?.items ?? [];

  const ask = async (q: string) => {
    const text = q.trim();
    if (text.length < 3 || pending) return;
    setPending(text);
    setError(null);
    setQuestion("");
    try {
      const { entry } = await api.ask(chat.id, text);
      setItems([entry, ...list]);
    } catch (e) {
      setError(e as ApiError);
      setQuestion(text);
    } finally {
      setPending(null);
    }
  };

  return (
    <div className="mx-auto max-w-3xl px-5 py-10">
      <h2 className="font-display text-4xl">Ask your chat anything</h2>
      <p className="mt-2 text-ink-2">
        Answers come only from your messages — found by search, in any language — and cite them. If the chat doesn&apos;t say, it
        will tell you.
      </p>

      {SHOWCASE && (
        <p className="mt-4 text-sm text-ink-2">These questions were answered ahead of time. The full app answers new ones.</p>
      )}
      {!SHOWCASE && <><form
        className="mt-8 flex gap-2"
        onSubmit={(e) => {
          e.preventDefault();
          ask(question);
        }}
      >
        <label htmlFor="ask" className="sr-only">
          Your question
        </label>
        <input
          id="ask"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          maxLength={500}
          placeholder="e.g. Who always cancels plans at the last minute?"
          className="h-12 flex-1 rounded-full border border-line bg-card px-5 text-[15px] placeholder:text-muted"
        />
        <Button className="h-12" disabled={question.trim().length < 3} loading={!!pending} type="submit">
          Ask
        </Button>
      </form>
      <div className="mt-3 flex flex-wrap gap-2">
        {SUGGESTIONS.map((s) => (
          <button
            key={s}
            onClick={() => ask(s)}
            disabled={!!pending}
            className="rounded-full border border-line px-3 py-1 text-[13px] text-ink-2 hover:border-ink/40 hover:text-ink disabled:opacity-50"
          >
            {s}
          </button>
        ))}
      </div></>}

      {error && (
        <div className="mt-6">
          <JobError code={error.code} message={error.message} onRetry={() => ask(question)} />
        </div>
      )}

      <ul className="mt-10 space-y-8">
        {pending && (
          <li className="space-y-3">
            <p className="ml-auto w-fit max-w-[85%] rounded-2xl rounded-br-md bg-ink px-4 py-2.5 text-paper">{pending}</p>
            <p className="flex items-center gap-2 text-sm text-muted" role="status">
              <Spinner /> Searching your chat and reading the relevant messages…
            </p>
          </li>
        )}
        {history.loading && !items && <Skeleton lines={3} />}
        {history.error && <Notice tone="error">{history.error.message}</Notice>}
        {list.map((e) => (
          <AnswerCard key={e.id} e={e} />
        ))}
      </ul>
      {!pending && !history.loading && !history.error && list.length === 0 && (
        <div className="mt-2 flex flex-col items-center text-center">
          <Figure caption="Search" className="aspect-[5/3] w-full max-w-[300px] px-7 py-4">
            <AskDrawing />
          </Figure>
          <p className="mt-4 max-w-[40ch] text-[15px] leading-relaxed text-ink-2">
            Ask a question and the answer appears here, with the messages it came from.
          </p>
        </div>
      )}
    </div>
  );
}
