"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useRef, useState, type CSSProperties } from "react";

import { ApiError, api } from "@/lib/api";
import { useAsync } from "@/lib/hooks";
import { SHOWCASE } from "@/lib/showcase";

import {
  CountDrawing,
  EvidenceGlyph,
  ExportGlyph,
  Figure,
  LanguageGlyph,
  PipelineArrow,
  ReadDrawing,
  RecastDrawing,
  SealGlyph,
  TickGlyph,
} from "./glyphs";
import { Button, Notice, Select, Skeleton, count, formatDate } from "./ui";

const UNIVERSE_WORDS = ["an anime", "a sitcom", "a fantasy kingdom", "a superhero universe"];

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

  const state = dragging ? "drag" : file ? "ready" : "idle";

  return (
    <div>
      <div
        data-state={state}
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={(e) => {
          if (!e.currentTarget.contains(e.relatedTarget as Node | null)) setDragging(false);
        }}
        onDrop={(e) => {
          e.preventDefault();
          setDragging(false);
          pick(e.dataTransfer.files[0]);
        }}
        className="feedpaper"
      >
        <span className="feedpaper-holes" aria-hidden />
        <div className="feedpaper-body min-w-0">
          <div className="flex items-center justify-between gap-3 border-b border-dashed border-ink/20 px-4 py-2.5">
            <span className="flex items-center gap-1.5 font-mono text-[12px] text-ink">
              <ExportGlyph className="h-5 w-5" />
              WhatsApp export
            </span>
            <span className="font-mono text-[11.5px] text-muted">.txt or .zip, up to {maxMb} MB</span>
          </div>
          <div className="flex min-h-56 flex-col items-center justify-center px-5 py-10 text-center">
            {file ? (
              <>
                <TickGlyph className="h-6 w-6 text-good" />
                <p className="mt-3 w-full font-mono text-[15px] text-ink">
                  <span
                    className="print-in"
                    style={{ "--chars": Math.min(file.name.length, 40) } as CSSProperties}
                    key={file.name}
                  >
                    {file.name}
                  </span>
                </p>
                <p className="tabular mt-1.5 text-[12.5px] text-ink-2">{(file.size / 1024).toFixed(0)} KB, ready to read</p>
                <button
                  className="mt-4 font-mono text-[12.5px] text-ink-2 underline decoration-ink/30 underline-offset-4 hover:text-ink"
                  onClick={() => setFile(null)}
                >
                  Choose a different file
                </button>
              </>
            ) : dragging ? (
              <p className="font-display text-[28px] leading-tight">Let go to feed it in</p>
            ) : (
              <>
                <p className="font-display text-[28px] leading-tight">Drop your chat export here</p>
                <p className="mt-2 max-w-[30ch] text-[15px] leading-relaxed text-ink-2">
                  Export the chat from WhatsApp without media, then drop the file on this sheet.
                </p>
                <Button variant="secondary" className="mt-6 border-ink/40 bg-card" onClick={() => input.current?.click()}>
                  Choose file
                </Button>
              </>
            )}
          </div>
          <input
            ref={input}
            type="file"
            accept=".txt,.zip,text/plain,application/zip"
            className="sr-only"
            aria-label="WhatsApp export file"
            onChange={(e) => pick(e.target.files?.[0])}
          />
        </div>
        <span className="feedpaper-holes" aria-hidden />
      </div>

      <label className="mt-8 flex cursor-pointer items-start gap-3 text-sm leading-relaxed">
        <input
          type="checkbox"
          checked={consent}
          onChange={(e) => setConsent(e.target.checked)}
          className="mt-1 h-4 w-4 shrink-0 accent-[var(--ink)]"
        />
        <span className="text-ink-2">
          I have permission from the people in this conversation to upload and analyse it, and I understand the results are for
          entertainment, not judgments about anyone&apos;s real personality.
        </span>
      </label>

      {error && (
        <div className="mt-4">
          <Notice tone="error">{error}</Notice>
        </div>
      )}

      <Button className="mt-5 h-11 w-full" disabled={!file || !consent} loading={busy} onClick={submit}>
        {busy ? "Reading your chat…" : "Read my chat"}
      </Button>
      <p className="mt-3 text-center text-xs text-muted">
        Parsing and statistics happen right away. AI analysis only runs when you ask for it.
      </p>

      <div className="mt-6 space-y-3 border-t border-line pt-4 text-sm">
        <details>
          <summary className="cursor-pointer text-ink-2 hover:text-ink">How do I export a WhatsApp chat?</summary>
          <ol className="mt-2 list-decimal space-y-1 pl-5 leading-relaxed text-ink-2">
            <li>Open the chat in WhatsApp.</li>
            <li>Android: ⋮ → More → Export chat. iPhone: tap the chat name → Export chat.</li>
            <li>
              Choose <strong className="font-medium text-ink">Without media</strong>, then save or send the file to this device.
            </li>
          </ol>
        </details>
        <details>
          <summary className="cursor-pointer text-ink-2 hover:text-ink">Dates came out wrong?</summary>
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
            <span className="text-xs text-muted">Set the order your phone writes dates in, then upload again.</span>
          </div>
        </details>
      </div>
    </div>
  );
}

/** Stands in for the uploader on the static showcase, which has no server to read a chat. */
function ShowcaseCard() {
  return (
    <div className="feedpaper">
      <span className="feedpaper-holes" aria-hidden />
      <div className="feedpaper-body min-w-0 px-6 py-8 sm:px-8">
        <p className="font-display text-[28px] leading-tight">Meet &ldquo;Goa Plan FINAL final&rdquo;</p>
        <SampleChat />
        <p className="mt-8 border-t border-dashed border-ink/20 pt-5 text-sm leading-relaxed text-ink-2">
          This is the demo edition, so there is nothing to upload here. The full app reads your own WhatsApp export.
        </p>
      </div>
      <span className="feedpaper-holes" aria-hidden />
    </div>
  );
}

function SampleChat() {
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const open = async () => {
    setBusy(true);
    setError(null);
    try {
      const chat = await api.openSample();
      router.push(`/chat/${chat.id}`);
    } catch (e) {
      setError((e as ApiError).message);
      setBusy(false);
    }
  };

  return (
    <div className={SHOWCASE ? "mt-5" : "mt-8"}>
      <Button variant={SHOWCASE ? "primary" : "secondary"} className={SHOWCASE ? "h-11" : "h-11 border-ink/40 bg-card"} loading={busy} onClick={open}>
        {busy ? "Opening the sample…" : "Explore a sample chat"}
      </Button>
      <p className="mt-2.5 max-w-[46ch] text-sm leading-relaxed text-ink-2">
        {SHOWCASE ? "Open" : "No export to hand? Open"} an invented group of five friends who have been planning the same Goa trip for years. Its
        results are ready to read.
      </p>
      {error && (
        <div className="mt-4">
          <Notice tone="error">{error}</Notice>
        </div>
      )}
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
    <section className="mx-auto max-w-6xl px-5 pb-16 pt-4">
      <div className="rule-dots" aria-hidden />
      <div className="mb-2 mt-5 flex flex-wrap items-baseline justify-between gap-3 border-b border-line pb-3">
        <h2 className="font-display text-[32px] leading-tight">Your chats</h2>
        <button className="font-mono text-[12.5px] text-bad underline-offset-4 hover:underline" onClick={removeAll}>
          Delete all my data
        </button>
      </div>
      <ul className="divide-y divide-line">
        {data.chats.map((c) => (
          <li key={c.id} className="grid gap-x-6 gap-y-1 py-4 sm:grid-cols-[1fr_auto_auto] sm:items-center">
            <Link href={`/chat/${c.id}`} className="group min-w-0">
              <span className="block truncate font-display text-[22px] leading-snug group-hover:underline group-hover:decoration-riso-blue group-hover:decoration-2 group-hover:underline-offset-4">
                {c.title}
              </span>
              <span className="tabular text-[12.5px] text-ink-2">
                {c.chat_type === "group" ? "Group" : "Direct chat"}, {count(c.participant_count, "person", "people")},{" "}
                {count(c.message_count, "message")}
              </span>
            </Link>
            <span className="tabular text-[12.5px] text-muted">Deletes {formatDate(c.expires_at)}</span>
            <Button size="sm" variant="ghost" loading={deleting === c.id} onClick={() => remove(c.id)}>
              Delete
            </Button>
          </li>
        ))}
      </ul>
    </section>
  );
}

const FEATURES = [
  {
    Glyph: EvidenceGlyph,
    title: "Evidence",
    body: () => "Every claim links to the messages behind it.",
  },
  {
    Glyph: LanguageGlyph,
    title: "Any language",
    body: () => "Hinglish, Hindi or English in. English out.",
  },
  {
    Glyph: SealGlyph,
    title: "Private",
    body: (days: number) => `Encrypted, visible only to you, deleted after ${days} days.`,
  },
];

const STEPS = [
  {
    title: "WhatsApp",
    Drawing: CountDrawing,
    lede: "Your export, counted.",
    body: "We read the file and measure who talks, when, how much and with what emoji. No AI yet: these numbers are calculated, and you see them straight away.",
  },
  {
    title: "Personalities",
    Drawing: ReadDrawing,
    lede: "Each person, read closely.",
    body: "When you ask, Gemini studies the conversation and describes each person and the group. Every trait cites the messages it came from, so you can check it.",
  },
  {
    title: "Fiction",
    Drawing: RecastDrawing,
    lede: "Your group, recast.",
    body: `Pick ${UNIVERSE_WORDS.slice(0, 4).join(", ")} or something of your own. The cast, the plot and the episode guide draw on your group's real running jokes.`,
  },
];

function Pipeline() {
  return (
    <section aria-labelledby="pipeline-title" className="mx-auto max-w-6xl px-5 pb-24 pt-8 md:pt-10">
      <div className="rule-dots" aria-hidden />
      <h2 id="pipeline-title" className="mt-6 max-w-xl font-display text-[40px] leading-[1.08]">
        From a text file to an episode guide
        <span className="block text-muted">in three readings.</span>
      </h2>
      <ol className="mt-12 grid gap-12 md:grid-cols-3 md:gap-8">
        {STEPS.map(({ title, lede, body, Drawing }, i) => (
          <li key={title} className="relative">
            <Figure caption={`Fig. ${i + 1}`} delay={i * 450} className="aspect-[16/10] px-6 py-4">
              <Drawing />
            </Figure>
            {i > 0 && <PipelineArrow className="absolute -left-8 top-[calc(50%-4.5rem)] hidden w-8 text-ink md:block" />}
            <h3 className="mt-6 flex items-baseline gap-2.5 text-[19px] font-semibold">
              <span className="tabular text-[12px] font-normal text-muted">
                <span className="sr-only">Step </span>
                {i + 1}
              </span>
              {title}
            </h3>
            <p className="mt-0.5 font-display text-[19px] italic text-ink-2">{lede}</p>
            <p className="mt-3 max-w-[36ch] text-[15.5px] leading-[1.65] text-ink-2">{body}</p>
          </li>
        ))}
      </ol>
    </section>
  );
}

export function Home() {
  const meta = useAsync(() => api.meta(), []);
  const days = meta.data ? Math.round(meta.data.retention_hours / 24) : 3;
  return (
    <>
      <section className="mx-auto grid max-w-6xl items-start gap-x-16 gap-y-12 px-5 py-14 md:grid-cols-[1.1fr_1fr] md:py-20">
        <div className="md:col-start-1 md:row-start-1 md:pt-6">
          <h1 className="font-display text-5xl leading-[1.04] sm:text-6xl">
            Your group chat,
            <span className="block text-muted">read closely, then retold as fiction.</span>
          </h1>
          <p className="mt-6 max-w-[52ch] text-lg leading-relaxed text-ink-2">
            Upload a WhatsApp export. Meet the personalities behind the messages, with every point backed by the messages
            themselves. Then see your friends recast as {UNIVERSE_WORDS.slice(0, 3).join(", ")} or {UNIVERSE_WORDS[3]}.
          </p>
          {!SHOWCASE && <SampleChat />}
        </div>
        <div className="md:col-start-2 md:row-span-2 md:row-start-1">
          {!SHOWCASE && meta.data && !meta.data.ai_configured && (
            <div className="mb-6">
              <Notice tone="warn" title="AI isn't connected yet">
                Uploads, parsing and statistics work. Personality, universe and Ask AI features need the server&apos;s Gemini API
                key.
              </Notice>
            </div>
          )}
          {SHOWCASE ? <ShowcaseCard /> : <Uploader maxMb={meta.data?.max_upload_mb ?? 50} />}
        </div>
        <dl className="grid max-w-xl md:col-start-1 md:row-start-2 md:-mt-2 gap-6 border-t border-line pt-6 sm:grid-cols-3 sm:gap-5">
          {FEATURES.map(({ Glyph, title, body }) => (
            <div key={title} className="flex gap-3 sm:block">
              <Glyph className="h-9 w-9 shrink-0" />
              <div>
                <dt className="font-semibold sm:mt-3">{title}</dt>
                <dd className="mt-1 text-sm leading-relaxed text-ink-2">{body(days)}</dd>
              </div>
            </div>
          ))}
        </dl>
      </section>
      {!SHOWCASE && <RecentChats />}
      <Pipeline />
    </>
  );
}
