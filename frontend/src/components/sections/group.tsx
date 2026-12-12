"use client";

import { useMemo, useState, type CSSProperties } from "react";

import { api } from "@/lib/api";
import { useAnalysis, useAsync } from "@/lib/hooks";
import type { EvidenceItem, GroupProfile, PairReport } from "@/lib/types";

import { Avatar, useChat } from "../chat-context";
import { EvidenceButton } from "../evidence";
import { DrawOnView, Figure, GroupDrawing, PairDrawing, RosetteGlyph } from "../glyphs";
import { AnalysisPanel } from "../generate";
import { Button, Eyebrow, KindTag, SectionTitle, Select, count } from "../ui";

function Names({ refs }: { refs: string[] }) {
  const { nameOfRef } = useChat();
  if (!refs.length) return null;
  return <span className="text-xs text-muted">{refs.map(nameOfRef).join(" · ")}</span>;
}

export function EvidenceItems({ items, columns = 2 }: { items: EvidenceItem[]; columns?: 1 | 2 | 3 }) {
  const cols = { 1: "", 2: "md:grid-cols-2", 3: "md:grid-cols-3" }[columns];
  return (
    <ul className={`grid gap-x-10 gap-y-6 ${cols}`}>
      {items.map((it, i) => (
        <li key={i}>
          <p className="font-medium">{it.title}</p>
          <p className="mt-1 text-ink-2">{it.description}</p>
          <div className="mt-2 flex flex-wrap items-center gap-3">
            <EvidenceButton ids={it.message_ids} title={it.title} />
            <Names refs={it.participants} />
          </div>
        </li>
      ))}
    </ul>
  );
}

const MAP_SIZE = 8;

/**
 * Who replies to whom, as measured by code: the most active people on a ring, joined by lines whose
 * weight is the number of replies between them. Sits beside the group's archetype.
 */
function ReplyMap() {
  const { chat } = useChat();
  const stats = useAsync(() => api.stats(chat.id), [chat.id]);
  const people = chat.participants.slice(0, MAP_SIZE);
  const edges = useMemo(() => {
    const shown = new Set(people.map((p) => p.id));
    const sum = new Map<string, number>();
    for (const it of stats.data?.interactions ?? []) {
      if (!shown.has(it.from_id) || !shown.has(it.to_id) || it.from_id === it.to_id) continue;
      const key = [it.from_id, it.to_id].sort().join("|");
      sum.set(key, (sum.get(key) ?? 0) + it.replies);
    }
    return [...sum.entries()].map(([k, replies]) => ({ a: k.split("|")[0], b: k.split("|")[1], replies }));
  }, [stats.data, people]);
  if (people.length < 2 || edges.length === 0) return null;

  const n = people.length;
  const pos = new Map(
    people.map((p, i) => {
      const angle = (i / n) * Math.PI * 2 - Math.PI / 2 + (n === 2 ? Math.PI / 2 : 0);
      return [p.id, { x: 50 + 34 * Math.cos(angle), y: 50 + 34 * Math.sin(angle) }];
    }),
  );
  const max = Math.max(...edges.map((e) => e.replies));
  const top = edges.reduce((a, b) => (b.replies > a.replies ? b : a));
  const name = (id: string) => people.find((p) => p.id === id)?.name ?? "";
  const hidden = chat.participants.length - n;

  return (
    <figure className="self-start">
      <Figure caption="Who replies to whom" className="aspect-square w-full">
        <svg viewBox="0 0 100 100" className="absolute inset-0 h-full w-full">
          {edges.map((e, k) => {
            const p = pos.get(e.a)!;
            const q = pos.get(e.b)!;
            const t = e.replies / max;
            return (
              <line
                key={`${e.a}-${e.b}`}
                x1={p.x}
                y1={p.y}
                x2={q.x}
                y2={q.y}
                stroke="currentColor"
                strokeLinecap="round"
                pathLength={1}
                data-stroke=""
                style={{ strokeWidth: 0.25 + t * 0.8, opacity: 0.4 + t * 0.6, "--i": k } as CSSProperties}
              />
            );
          })}
        </svg>
        {people.map((p) => {
          const { x, y } = pos.get(p.id)!;
          return (
            <div
              key={p.id}
              data-ink=""
              className="absolute flex w-20 -translate-x-1/2 -translate-y-1/2 flex-col items-center"
              style={{ left: `${x}%`, top: `${y}%` }}
            >
              <Avatar participant={p} size={38} />
              <span className="mt-1 max-w-full truncate rounded bg-paper/80 px-1 text-[12px] leading-tight">{p.name}</span>
            </div>
          );
        })}
      </Figure>
      <figcaption className="mt-3 text-[13px] leading-relaxed text-ink-2">
        Line weight shows how often two people reply to each other, counted from the messages. Most back-and-forth:{" "}
        <span className="font-medium text-ink">
          {name(top.a)} and {name(top.b)}
        </span>{" "}
        <span className="tabular text-muted">({count(top.replies, "reply", "replies")})</span>.
        {hidden > 0 && <span className="text-muted"> Showing the {n} most active people.</span>}
      </figcaption>
    </figure>
  );
}

function GroupView({ g }: { g: GroupProfile }) {
  const { byRef } = useChat();
  return (
    <div className="space-y-14">
      <header className="grid gap-10 border-b border-line pb-8 lg:grid-cols-[minmax(0,1fr)_340px] lg:gap-14">
        <div>
          <div className="flex items-center gap-2">
            <Eyebrow>Group archetype</Eyebrow>
            <KindTag kind="interpretation" />
          </div>
          <h2 className="mt-2 font-display text-5xl leading-[1.05]">{g.archetype_title}</h2>
          <p className="mt-3 max-w-2xl text-lg text-ink-2">{g.archetype_summary}</p>
          <div className="prose-report mt-6 max-w-3xl text-[17px] leading-relaxed">
            {g.personality.map((p, i) => (
              <p key={i}>{p}</p>
            ))}
          </div>
        </div>
        <ReplyMap />
      </header>

      <section>
        <h3 className="mb-6 font-display text-3xl">The awards</h3>
        <DrawOnView>
          <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {g.awards.map((a, i) => {
              const winner = byRef[a.participant];
              return (
                <li key={i} className="flex flex-col rounded-xl border border-line bg-card p-5">
                  <div className="flex items-start justify-between gap-3">
                    <p className="label-mono pt-1 text-accent-ink">{a.title}</p>
                    <RosetteGlyph className="h-8 w-8 shrink-0" />
                  </div>
                  <div className="mt-3 flex items-center gap-3">
                    {winner && <Avatar participant={winner} size={34} />}
                    <p className="font-display text-2xl leading-tight">{winner?.name ?? "—"}</p>
                  </div>
                  <p className="mt-3 flex-1 text-sm text-ink-2">{a.reason}</p>
                  <div className="mt-3">
                    <EvidenceButton ids={a.message_ids} title={a.title} />
                  </div>
                </li>
              );
            })}
          </ul>
        </DrawOnView>
      </section>

      <section className="grid gap-x-12 gap-y-12 lg:grid-cols-[1fr_1fr]">
        <div>
          <h3 className="mb-5 font-display text-2xl">Collective humour</h3>
          <EvidenceItems items={[g.collective_humour]} columns={1} />
        </div>
        <div>
          <h3 className="mb-5 font-display text-2xl">If this group were fiction</h3>
          <EvidenceItems items={[g.fictional_identity]} columns={1} />
        </div>
      </section>

      <section>
        <h3 className="mb-5 font-display text-2xl">Roles in the conversation</h3>
        <ul className="divide-y divide-line border-y border-line">
          {g.roles.map((r, i) => {
            const p = byRef[r.participant];
            return (
              <li key={i} className="grid gap-3 py-4 sm:grid-cols-[14rem_1fr_auto] sm:items-center">
                <span className="flex items-center gap-3">
                  {p && <Avatar participant={p} size={30} />}
                  <span>
                    <span className="block font-medium">{p?.name ?? r.participant}</span>
                    <span className="text-xs text-accent-ink">{r.role}</span>
                  </span>
                </span>
                <span className="text-ink-2">{r.description}</span>
                <EvidenceButton ids={r.message_ids} title={`${p?.name}: ${r.role}`} />
              </li>
            );
          })}
        </ul>
        <p className="mt-2 text-xs text-muted">Roles describe conversational dynamics, never status or importance.</p>
      </section>

      {[
        ["Inside jokes", g.inside_jokes],
        ["Recurring discussion patterns", g.discussion_patterns],
        ["Traditions", g.traditions],
        ["Dynamics", g.dynamics],
        ["Distinctive group behaviours", g.distinctive_behaviours],
      ].map(([title, items]) =>
        (items as EvidenceItem[]).length ? (
          <section key={title as string}>
            <h3 className="mb-5 font-display text-2xl">{title as string}</h3>
            <EvidenceItems items={items as EvidenceItem[]} />
          </section>
        ) : null,
      )}

      <section className="max-w-3xl">
        <h3 className="mb-3 font-display text-2xl">How the group has changed</h3>
        <p className="text-ink-2">{g.evolution}</p>
      </section>

      {g.pairs.length > 0 && (
        <section>
          <h3 className="mb-5 font-display text-2xl">Notable pairs</h3>
          <ul className="grid gap-4 md:grid-cols-2">
            {g.pairs.map((p, i) => (
              <li key={i} className="rounded-xl border border-line p-4">
                <p className="text-xs text-muted">{p.participants.map((r) => byRef[r]?.name ?? r).join(" × ")}</p>
                <p className="mt-1 font-medium">{p.label}</p>
                <p className="mt-1 text-sm text-ink-2">{p.description}</p>
                <div className="mt-2">
                  <EvidenceButton ids={p.message_ids} title={p.label} />
                </div>
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}

function PairExplorer() {
  const { chat } = useChat();
  const people = chat.participants;
  const [a, setA] = useState(people[0]?.id ?? "");
  const [b, setB] = useState(people[1]?.id ?? "");
  const [chosen, setChosen] = useState<[string, string] | null>(null);
  const subject = chosen ? [...chosen].sort().join("|") : "";
  const analysis = useAnalysis<PairReport>(
    chat.id,
    "pair",
    subject,
    { kind: "pair", participant_id: chosen?.[0], other_participant_id: chosen?.[1] },
    !!chosen,
  );
  const options = people.map((p) => ({ value: p.id, label: p.name }));
  return (
    <section className="rounded-2xl bg-paper-2 px-6 py-8">
      <h3 className="font-display text-3xl">Pick any two</h3>
      <p className="mt-1 text-sm text-ink-2">
        A deep dive into how two people interact in this chat. No romance or rankings — just dynamics.
      </p>
      <div className="mt-5 flex flex-wrap items-center gap-3">
        <Select ariaLabel="First person" value={a} onChange={setA} options={options} />
        <span className="text-muted">×</span>
        <Select ariaLabel="Second person" value={b} onChange={setB} options={options} />
        <Button size="sm" disabled={!a || !b || a === b} onClick={() => setChosen([a, b])}>
          Compare
        </Button>
      </div>
      {chosen && (
        <div className="mt-6">
          <AnalysisPanel
            analysis={analysis}
            figure={{ caption: "Pair", drawing: <PairDrawing /> }}
            title="Analyse this pair"
            description="One AI call using their exchanges."
            cta="Analyse the pair"
          >
            {(art) => (
              <div className="space-y-8">
                <div>
                  <p className="font-display text-3xl">{art.data.label}</p>
                  <p className="mt-2 max-w-3xl text-ink-2">{art.data.summary}</p>
                  <p className="mt-3 max-w-3xl italic">{art.data.compatibility_take}</p>
                </div>
                <EvidenceItems items={[...art.data.dynamics, ...art.data.contrasts, ...art.data.shared_jokes]} />
              </div>
            )}
          </AnalysisPanel>
        </div>
      )}
    </section>
  );
}

export function GroupSection() {
  const { chat } = useChat();
  const analysis = useAnalysis<GroupProfile>(chat.id, "group", "", { kind: "group" });
  return (
    <div className="mx-auto max-w-6xl px-5 py-10">
      <SectionTitle eyebrow="Module B" title="The group, as a whole" />
      <AnalysisPanel
        analysis={analysis}
        figure={{ caption: "The group", drawing: <GroupDrawing /> }}
        title="Analyse the group"
        description="Reads the whole conversation to find the group's identity, humour, traditions, roles and evidence-backed awards."
        cta="Analyse the group"
      >
        {(a) => <GroupView g={a.data} />}
      </AnalysisPanel>
      {chat.participants.length >= 2 && (
        <div className="mt-16">
          <PairExplorer />
        </div>
      )}
    </div>
  );
}
