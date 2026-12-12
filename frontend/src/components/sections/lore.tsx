"use client";

import { useAnalysis } from "@/lib/hooks";
import type { Lore } from "@/lib/types";

import { useChat } from "../chat-context";
import { EvidenceButton } from "../evidence";
import { AnalysisPanel } from "../generate";
import { KindTag, formatDate } from "../ui";
import { EvidenceItems } from "./group";

const STATUS: Record<string, string> = { active: "Still running", retired: "Retired", legendary: "Legendary" };

function LoreView({ lore }: { lore: Lore }) {
  const { nameOfRef } = useChat();
  return (
    <div className="space-y-16">
      <section>
        <div className="mb-2 flex items-center gap-2">
          <h3 className="font-display text-4xl">The Inside Joke Museum</h3>
          <KindTag kind="observed" />
        </div>
        <p className="mb-6 text-sm text-ink-2">First appearances are taken from the earliest cited message, not guessed.</p>
        <ul className="grid gap-5 md:grid-cols-2">
          {lore.museum.map((ex, i) => (
            <li key={i} className="relative rounded-2xl border border-line bg-card p-6">
              <span className="tabular absolute right-5 top-5 text-xs text-muted">Exhibit {String(i + 1).padStart(2, "0")}</span>
              <p className="text-xs uppercase tracking-wider text-accent-ink">{STATUS[ex.status] ?? ex.status}</p>
              <p className="mt-2 pr-16 font-display text-3xl leading-tight">{ex.name}</p>
              {ex.first_seen && <p className="mt-1 text-xs text-muted">First seen {formatDate(ex.first_seen)}</p>}
              <p className="mt-3 text-ink-2">{ex.origin_story}</p>
              <p className="mt-2 text-sm italic text-ink-2">{ex.why_it_endures}</p>
              <div className="mt-4 flex flex-wrap gap-2">
                <EvidenceButton ids={ex.message_ids} title={ex.name} />
                {ex.first_message_id && <EvidenceButton ids={[ex.first_message_id]} title={`Where “${ex.name}” began`} />}
              </div>
            </li>
          ))}
        </ul>
      </section>

      {lore.events.length > 0 && (
        <section>
          <h3 className="mb-6 font-display text-3xl">A history of the group</h3>
          <ol className="relative space-y-6 border-l border-line pl-6">
            {lore.events.map((e, i) => (
              <li key={i} className="relative">
                <span className="absolute -left-[29px] top-1.5 h-2.5 w-2.5 rounded-full bg-accent" aria-hidden />
                <p className="tabular text-xs text-muted">{formatDate(e.date)}</p>
                <p className="font-medium">{e.title}</p>
                <p className="mt-0.5 text-ink-2">{e.description}</p>
                <div className="mt-2">
                  <EvidenceButton ids={e.message_ids} title={e.title} />
                </div>
              </li>
            ))}
          </ol>
        </section>
      )}

      <section className="rounded-3xl bg-paper-2 px-6 py-10 sm:px-10">
        <div className="flex items-center gap-2">
          <p className="text-xs uppercase tracking-[0.3em] text-muted">The constitution</p>
          <KindTag kind="interpretation" />
        </div>
        <p className="mt-4 max-w-3xl font-display text-2xl italic leading-snug">{lore.constitution_preamble}</p>
        <ol className="mt-8 grid gap-6 md:grid-cols-2">
          {lore.constitution.map((a, i) => (
            <li key={i}>
              <p className="tabular text-xs uppercase tracking-wider text-muted">Article {i + 1}</p>
              <p className="font-medium">{a.title}</p>
              <p className="mt-1 text-ink-2">{a.text}</p>
            </li>
          ))}
        </ol>
      </section>

      <section className="grid gap-12 lg:grid-cols-2">
        <div>
          <h3 className="mb-5 font-display text-3xl">Unwritten rules</h3>
          <ol className="list-decimal space-y-4 pl-5">
            {lore.unwritten_rules.map((r, i) => (
              <li key={i}>
                <p className="font-medium">{r.rule}</p>
                <p className="mt-0.5 text-sm text-ink-2">{r.explanation}</p>
                <div className="mt-1.5">
                  <EvidenceButton ids={r.message_ids} title={r.rule} />
                </div>
              </li>
            ))}
          </ol>
        </div>
        <div className="space-y-10">
          <div>
            <h3 className="mb-5 font-display text-3xl">Nicknames &amp; references</h3>
            <ul className="space-y-3">
              {lore.nicknames.map((n, i) => (
                <li key={i} className="flex flex-wrap items-baseline justify-between gap-2 border-b border-line pb-2">
                  <span>
                    <span className="font-medium">“{n.nickname}”</span>{" "}
                    <span className="text-ink-2">→ {n.refers_to ? nameOfRef(n.refers_to) : n.refers_to_other ?? "unknown"}</span>
                  </span>
                  <EvidenceButton ids={n.message_ids} title={`“${n.nickname}”`} />
                </li>
              ))}
            </ul>
          </div>
          <div>
            <h3 className="mb-5 font-display text-3xl">Phrasebook</h3>
            <ul className="space-y-3">
              {lore.recurring_phrases.map((p, i) => (
                <li key={i} className="border-b border-line pb-2">
                  <div className="flex flex-wrap items-baseline justify-between gap-2">
                    <span className="font-medium">“{p.phrase}”</span>
                    <EvidenceButton ids={p.message_ids} title={`“${p.phrase}”`} />
                  </div>
                  <p className="text-sm text-ink-2">{p.meaning}</p>
                </li>
              ))}
            </ul>
          </div>
        </div>
      </section>

      {(lore.traditions.length > 0 || lore.recurring_incidents.length > 0) && (
        <section className="grid gap-12 lg:grid-cols-2">
          <div>
            <h3 className="mb-5 font-display text-3xl">Traditions</h3>
            <EvidenceItems items={lore.traditions} columns={1} />
          </div>
          <div>
            <h3 className="mb-5 font-display text-3xl">It keeps happening</h3>
            <EvidenceItems items={lore.recurring_incidents} columns={1} />
          </div>
        </section>
      )}
    </div>
  );
}

export function LoreSection() {
  const { chat } = useChat();
  const analysis = useAnalysis<Lore>(chat.id, "lore", "", { kind: "lore" });
  return (
    <div className="mx-auto max-w-6xl px-5 py-10">
      <p className="text-xs uppercase tracking-[0.14em] text-muted">Module E</p>
      <h2 className="mb-8 font-display text-4xl">The archives</h2>
      <AnalysisPanel
        analysis={analysis}
        title="Open the archives"
        description="Your group's historian: running jokes and where they started, traditions, nicknames, a timeline, and a constitution."
        cta="Build the lore archive"
      >
        {(a) => <LoreView lore={a.data} />}
      </AnalysisPanel>
    </div>
  );
}
