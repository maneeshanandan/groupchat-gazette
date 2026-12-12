"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useRef, useState } from "react";

import { ApiError, api } from "@/lib/api";
import { useAsync } from "@/lib/hooks";

import { Button, Eyebrow, Notice, Select, Skeleton, cx, formatDate, count } from "./ui";

const UNIVERSE_WORDS = ["an anime", "a sitcom", "a fantasy kingdom", "a superhero universe", "a horror movie", "a school drama"];

function Uploader({ maxMb }: { maxMb: number }) {
  const router = useRouter();
  const input = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<File | null>(null);
  const [consent, setConsent] = useState(false);
  const [dateOrder, setDateOrder] = useState<"" | "DMY" | "MDY" | "YMD">("");
  const [dragging, setDragging] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const pick = (f: File | undefined) => {
    setError(null);
    if (!f) return;
    const ext = f.name.toLowerCase().split(".").pop();
    if (ext !== "txt" && ext !== "zip") {
      setError("Choose the .txt (or .zip) file that WhatsApp exports.");
      return;
    }
    if (f.size > maxMb * 1024 * 1024) {
      setError(`That file is larger than the ${maxMb} MB limit.`);
      return;
    }
    setFile(f);
  };

  const submit = async () => {
    if (!file || !consent) return;
    setBusy(true);
    setError(null);
    try {
      const chat = await api.uploadChat(file, dateOrder || undefined);
      router.push(`/chat/${chat.id}`);
    } catch (e) {
      setError((e as ApiError).message);
      setBusy(false);
    }
  };

  return (
    <div className="rounded-2xl border border-line bg-card p-5 sm:p-6">
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragging(false);
          pick(e.dataTransfer.files[0]);
        }}
        className={cx(
          "flex flex-col items-center justify-center rounded-xl border-2 border-dashed px-6 py-10 text-center transition-colors",
          dragging ? "border-accent bg-accent-soft/40" : "border-line",
        )}
      >
        {file ? (
          <>
            <p className="font-medium">{file.name}</p>
            <p className="tabular mt-1 text-sm text-muted">{(file.size / 1024).toFixed(0)} KB · ready to read</p>
            <button className="mt-3 text-sm text-accent-ink hover:underline" onClick={() => setFile(null)}>
              Choose a different file
            </button>
          </>
        ) : (
          <>
            <p className="font-display text-2xl">Drop your WhatsApp export here</p>
            <p className="mt-1 text-sm text-ink-2">A .txt file (or the .zip WhatsApp makes), up to {maxMb} MB</p>
            <Button variant="secondary" className="mt-5" onClick={() => input.current?.click()}>
              Choose file
            </Button>
          </>
        )}
        <input
          ref={input}
          type="file"
          accept=".txt,.zip,text/plain,application/zip"
          className="sr-only"
          aria-label="WhatsApp export file"
          onChange={(e) => pick(e.target.files?.[0])}
        />
      </div>

      <label className="mt-5 flex cursor-pointer items-start gap-3 text-sm">
        <input
          type="checkbox"
          checked={consent}
          onChange={(e) => setConsent(e.target.checked)}
          className="mt-0.5 h-4 w-4 accent-[var(--accent)]"
        />
        <span className="text-ink-2">
          I have permission from the people in this conversation to upload and analyse it, and I understand the results are
          for entertainment — not judgments about anyone&apos;s real personality.
        </span>
      </label>

      <details className="mt-4 text-sm">
        <summary className="cursor-pointer text-muted hover:text-ink">Advanced: date format</summary>
        <div className="mt-3 flex flex-wrap items-center gap-3">
          <Select
            ariaLabel="Date format"
            value={dateOrder}
            onChange={setDateOrder}
            options={[
              { value: "", label: "Detect automatically" },
              { value: "DMY", label: "Day / Month / Year" },
              { value: "MDY", label: "Month / Day / Year" },
              { value: "YMD", label: "Year / Month / Day" },
            ]}
          />
          <span className="text-xs text-muted">Only needed if dates come out wrong.</span>
        </div>
      </details>

      {error && (
        <div className="mt-4">
          <Notice tone="error">{error}</Notice>
        </div>
      )}

      <Button className="mt-5 w-full" disabled={!file || !consent} loading={busy} onClick={submit}>
        {busy ? "Reading your chat…" : "Read my chat"}
      </Button>
      <p className="mt-3 text-center text-xs text-muted">
        Parsing and statistics happen right away. AI analysis only runs when you ask for it.
      </p>
    </div>
  );
}

function RecentChats() {
  const { data, error, loading, reload } = useAsync(() => api.listChats(), []);
  const [deleting, setDeleting] = useState<string | null>(null);
  if (loading) return <Skeleton lines={2} />;
  if (error) return <Notice tone="error">{error.message}</Notice>;
  if (!data || data.chats.length === 0) return null;

  const remove = async (id: string) => {
    if (!window.confirm("Delete this chat and every analysis made from it? This can't be undone.")) return;
    setDeleting(id);
    try {
      await api.deleteChat(id);
      reload();
    } finally {
      setDeleting(null);
    }
  };
  const removeAll = async () => {
    if (!window.confirm("Delete all your chats and analyses? This can't be undone.")) return;
    await api.deleteSession();
    reload();
  };

  return (
    <section className="mx-auto max-w-6xl px-5 pb-16">
      <div className="mb-3 flex items-baseline justify-between">
        <h2 className="font-display text-2xl">Your chats</h2>
        <button className="text-sm text-bad hover:underline" onClick={removeAll}>
          Delete all my data
        </button>
      </div>
      <ul className="divide-y divide-line border-y border-line">
        {data.chats.map((c) => (
          <li key={c.id} className="flex flex-wrap items-center justify-between gap-3 py-3">
            <Link href={`/chat/${c.id}`} className="group min-w-0">
              <span className="block truncate font-medium group-hover:underline">{c.title}</span>
              <span className="tabular text-sm text-muted">
                {c.chat_type === "group" ? "Group" : "Direct chat"} · {c.participant_count} people · {count(c.message_count, "message")} ·
                deletes {formatDate(c.expires_at)}
              </span>
            </Link>
            <Button size="sm" variant="ghost" loading={deleting === c.id} onClick={() => remove(c.id)}>
              Delete
            </Button>
          </li>
        ))}
      </ul>
    </section>
  );
}

export function Home() {
  const meta = useAsync(() => api.meta(), []);
  return (
    <>
      <section className="mx-auto grid max-w-6xl gap-10 px-5 py-12 md:grid-cols-[1.05fr_1fr] md:py-16">
        <div className="flex flex-col justify-center">
          <Eyebrow>WhatsApp → personalities → fiction</Eyebrow>
          <h1 className="mt-3 font-display text-5xl leading-[1.02] sm:text-6xl">
            Your group chat,
            <br />
            <span className="italic text-accent">finally explained.</span>
          </h1>
          <p className="mt-5 max-w-lg text-lg leading-relaxed text-ink-2">
            Upload a WhatsApp export. Meet the personalities behind the messages — backed by the actual messages — then see
            your whole friend group recast as {UNIVERSE_WORDS.slice(0, 3).join(", ")} or {UNIVERSE_WORDS[3]}.
          </p>
          <dl className="mt-8 grid max-w-lg grid-cols-3 gap-4 border-t border-line pt-5 text-sm">
            <div>
              <dt className="font-medium">Evidence</dt>
              <dd className="mt-1 text-ink-2">Every claim links to the messages behind it.</dd>
            </div>
            <div>
              <dt className="font-medium">Any language</dt>
              <dd className="mt-1 text-ink-2">Hinglish, Hindi or English in — English out.</dd>
            </div>
            <div>
              <dt className="font-medium">Private</dt>
              <dd className="mt-1 text-ink-2">
                Encrypted, yours only, auto-deleted after {meta.data ? Math.round(meta.data.retention_hours / 24) : 3} days.
              </dd>
            </div>
          </dl>
        </div>
        <div>
          {meta.data && !meta.data.ai_configured && (
            <div className="mb-4">
              <Notice tone="warn" title="AI isn't connected yet">
                Uploads, parsing and statistics work. Personality, universe and Ask AI features need the server&apos;s Gemini API
                key.
              </Notice>
            </div>
          )}
          <Uploader maxMb={meta.data?.max_upload_mb ?? 50} />
          <details className="mt-4 text-sm text-ink-2">
            <summary className="cursor-pointer text-muted hover:text-ink">How do I export a WhatsApp chat?</summary>
            <ol className="mt-2 list-decimal space-y-1 pl-5">
              <li>Open the chat in WhatsApp.</li>
              <li>
                Android: ⋮ → More → Export chat. iPhone: tap the chat name → Export chat.
              </li>
              <li>Choose <strong>Without media</strong>, then save or send the file to this device.</li>
            </ol>
          </details>
        </div>
      </section>
      <RecentChats />
    </>
  );
}
