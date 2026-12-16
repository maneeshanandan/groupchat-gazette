"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useMemo, useState } from "react";

import { useAnalysis, useArtifact } from "@/lib/hooks";
import {
  DEFAULT_CONFIG,
  type AnalysisConfig,
  type Behaviour,
  type Linked,
  type MatchCategory,
  type Matches,
  type Observation,
  type Profile,
  type RoastSetData,
} from "@/lib/types";

import { Avatar, useChat } from "../chat-context";
import { EvidenceButton } from "../evidence";
import { ProfileDrawing } from "../glyphs";
import { SHOWCASE } from "@/lib/showcase";

import { AnalysisPanel } from "../generate";
import { Button, EmptyState, Eyebrow, Field, KindTag, Segmented, Select, SectionTitle, cx, count } from "../ui";

export function PeopleIndex() {
  const { chat } = useChat();
  return (
    <div className="mx-auto max-w-6xl px-5 py-10">
      <SectionTitle title="Who are you reading today?" />
      <p className="-mt-2 mb-8 max-w-2xl text-ink-2">
        Each profile is built from someone&apos;s own messages and the conversations around them, verified against the chat, and
        linked to the evidence. It describes how they come across here — not who they are everywhere.
      </p>
      <ul className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {chat.participants.map((p) => (
          <li key={p.id}>
            <Link
              href={`/chat/${chat.id}/people/${p.id}`}
              className="flex items-center gap-4 rounded-xl border border-line bg-card px-4 py-4 transition-colors hover:border-ink/30"
            >
              <Avatar participant={p} size={44} />
              <span className="min-w-0">
                <span className="block truncate font-medium">{p.name}</span>
                <span className="tabular text-sm text-muted">{count(p.message_count, "message")}</span>
              </span>
            </Link>
          </li>
        ))}
      </ul>
    </div>
  );
}

function obsIndex(behaviour: Behaviour | undefined) {
  return Object.fromEntries((behaviour?.observations ?? []).map((o) => [o.id, o]));
}

function idsFor(obsIds: string[], index: Record<string, Observation>) {
  return Array.from(new Set(obsIds.flatMap((id) => index[id]?.message_ids ?? []))).slice(0, 12);
}

function LinkedList({ items, index }: { items: Linked[]; index: Record<string, Observation> }) {
  return (
    <ul className="space-y-4">
      {items.map((it, i) => (
        <li key={i}>
          <div className="flex flex-wrap items-baseline gap-x-3 gap-y-1">
            <p className="font-medium">{it.title}</p>
            <EvidenceButton ids={idsFor(it.observation_ids, index)} title={it.title} />
          </div>
          <p className="mt-0.5 text-ink-2">{it.description}</p>
        </li>
      ))}
    </ul>
  );
}

function ProfileView({ profile, behaviour }: { profile: Profile; behaviour?: Behaviour }) {
  const index = useMemo(() => obsIndex(behaviour), [behaviour]);
  return (
    <div className="space-y-12">
      <header className="border-b border-line pb-8">
        <div className="flex items-center gap-2">
          <Eyebrow>Archetype</Eyebrow>
          <KindTag kind="interpretation" />
        </div>
        <h2 className="mt-2 font-display text-5xl leading-[1.05]">{profile.archetype_title}</h2>
        <p className="mt-3 max-w-2xl text-lg text-ink-2">{profile.archetype_summary}</p>
        <blockquote className="mt-6 border-l-2 border-accent pl-4 font-display text-2xl italic leading-snug">
          {profile.signature_sentence}
        </blockquote>
      </header>

      <section className="prose-report max-w-3xl text-[17px] leading-relaxed">
        {profile.narrative.map((p, i) => (
          <p key={i}>{p}</p>
        ))}
      </section>

      <section className="grid gap-x-12 gap-y-10 md:grid-cols-2">
        <div>
          <h3 className="mb-4 font-display text-2xl">Signature traits</h3>
          <LinkedList items={profile.signature_traits} index={index} />
        </div>
        <div>
          <h3 className="mb-4 font-display text-2xl">Communication fingerprint</h3>
          <LinkedList items={profile.communication_fingerprint} index={index} />
        </div>
        <div>
          <h3 className="mb-4 font-display text-2xl">Humour</h3>
          <p className="font-medium">{profile.humour_profile.style}</p>
          <p className="mt-1 text-ink-2">{profile.humour_profile.mechanics}</p>
          <div className="mt-2">
            <EvidenceButton ids={idsFor(profile.humour_profile.observation_ids, index)} title={profile.humour_profile.style} />
          </div>
        </div>
        <div>
          <h3 className="mb-4 font-display text-2xl">Role in the group</h3>
          <LinkedList items={[profile.group_role]} index={index} />
        </div>
        <div>
          <h3 className="mb-4 font-display text-2xl">Conversation habits</h3>
          <LinkedList items={profile.conversation_habits} index={index} />
        </div>
        <div>
          <h3 className="mb-4 font-display text-2xl">Distinctive behaviours</h3>
          <LinkedList items={profile.distinctive_behaviours} index={index} />
        </div>
      </section>

      <section className="rounded-2xl bg-paper-2 px-6 py-8">
        <h3 className="mb-5 font-display text-2xl">Contradictions &amp; dualities</h3>
        <div className="grid gap-6 md:grid-cols-2">
          {profile.contradictions.map((c, i) => (
            <div key={i}>
              <p className="font-medium">{c.title}</p>
              <p className="mt-1 text-ink-2">{c.description}</p>
              <div className="mt-2">
                <EvidenceButton ids={idsFor(c.observation_ids, index)} title={c.title} />
              </div>
            </div>
          ))}
        </div>
      </section>

      <section>
        <h3 className="mb-4 font-display text-2xl">By topic</h3>
        <dl className="divide-y divide-line border-y border-line">
          {profile.topic_behaviour.map((t, i) => (
            <div key={i} className="grid gap-2 py-3 sm:grid-cols-[12rem_1fr_auto] sm:items-baseline">
              <dt className="font-medium">{t.topic}</dt>
              <dd className="text-ink-2">{t.behaviour}</dd>
              <dd>
                <EvidenceButton ids={idsFor(t.observation_ids, index)} title={t.topic} />
              </dd>
            </div>
          ))}
        </dl>
      </section>

      <section className="grid gap-x-12 gap-y-10 md:grid-cols-2">
        <div>
          <h3 className="mb-4 font-display text-2xl">Strengths in conversation</h3>
          <LinkedList items={profile.strengths} index={index} />
        </div>
        <div>
          <h3 className="mb-4 font-display text-2xl">Possible blind spots</h3>
          <LinkedList items={profile.blind_spots} index={index} />
        </div>
      </section>
      {profile.changes_over_time && (
        <section className="max-w-3xl">
          <h3 className="mb-2 font-display text-2xl">How they&apos;ve changed</h3>
          <p className="text-ink-2">{profile.changes_over_time}</p>
        </section>
      )}
    </div>
  );
}

const FREQ_LABEL = { "one-off": "One-off", occasional: "Occasional", recurring: "Recurring", constant: "Constant" } as const;

function Observations({ behaviour, coverage }: { behaviour: Behaviour; coverage?: { windows_analysed: number; windows_total: number } }) {
  const [open, setOpen] = useState(false);
  const shown = open ? behaviour.observations : behaviour.observations.slice(0, 6);
  return (
    <section>
      <div className="mb-4 flex flex-wrap items-center gap-2">
        <h3 className="font-display text-2xl">The evidence file</h3>
        <KindTag kind="observed" />
      </div>
      <p className="mb-5 max-w-2xl text-sm text-ink-2">
        {behaviour.observations.length} verified observations. Each was checked by code (citations exist and were written by this
        person) and by an independent AI review.
        {coverage && coverage.windows_total > coverage.windows_analysed &&
          ` This chat is long: ${coverage.windows_analysed} of ${coverage.windows_total} time windows were analysed, spread evenly across the whole history.`}
      </p>
      <ul className="grid gap-4 md:grid-cols-2">
        {shown.map((o) => (
          <li key={o.id} className="rounded-xl border border-line bg-card p-4">
            <div className="flex flex-wrap items-center gap-2 text-xs text-muted">
              <span className="label-mono">{o.category.replaceAll("_", " ")}</span>
              <span>·</span>
              <span>{FREQ_LABEL[o.frequency]}</span>
              <span>·</span>
              <span className={cx(o.evidence_strength === "weak" && "text-warn")}>{o.evidence_strength} evidence</span>
            </div>
            <p className="mt-2 font-medium">{o.title}</p>
            <p className="mt-1 text-sm text-ink-2">{o.observation}</p>
            {o.alternative_interpretation && (
              <p className="mt-2 text-xs text-muted">
                <span className="font-medium">Another reading:</span> {o.alternative_interpretation}
              </p>
            )}
            <div className="mt-3">
              <EvidenceButton ids={o.message_ids} title={o.title} />
            </div>
          </li>
        ))}
      </ul>
      {behaviour.observations.length > 6 && (
        <Button variant="ghost" size="sm" className="mt-4" onClick={() => setOpen((v) => !v)}>
          {open ? "Show fewer" : `Show all ${behaviour.observations.length}`}
        </Button>
      )}
    </section>
  );
}

const ROAST_CATEGORY: Record<string, string> = {
  overall: "Overall",
  communication: "Communication",
  humour: "Humour",
  contradictions: "Contradictions",
  group_role: "Group role",
  fictional: "Fictional comparison",
};

function Roasts({ pid, name, config }: { pid: string; name: string; config: AnalysisConfig }) {
  const { chat } = useChat();
  const [level, setLevel] = useState(config.roast);
  const cfg = { ...config, roast: level };
  const analysis = useAnalysis<RoastSetData>(chat.id, "roasts", pid, { kind: "roasts", participant_id: pid, config: cfg });
  const behaviour = useArtifact<Behaviour>(chat.id, "behaviour", pid);
  const index = useMemo(() => obsIndex(behaviour.artifact?.data), [behaviour.artifact]);
  const [copied, setCopied] = useState(false);

  const copy = async (text: string) => {
    await navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 1600);
  };

  return (
    <section>
      <div className="mb-5 flex flex-wrap items-end justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h3 className="font-display text-3xl">The roast</h3>
            <KindTag kind="interpretation" />
          </div>
          <p className="mt-1 text-sm text-ink-2">Built only on verified behaviour. Never about looks, health, family or anything private.</p>
        </div>
        <div className="flex items-center gap-3">
          {!SHOWCASE && (
            <Segmented
              label="Roast intensity"
              value={level}
              onChange={setLevel}
              options={[
                { value: "light", label: "Light" },
                { value: "medium", label: "Medium" },
                { value: "high", label: "High" },
              ]}
            />
          )}
          {analysis.artifact && (analysis.artifact.config?.roast ?? "high") !== level && (
            <Button size="sm" onClick={() => analysis.run()}>
              Apply
            </Button>
          )}
        </div>
      </div>
      <AnalysisPanel
        analysis={analysis}
        title={`Roast ${name}`}
        description="Uses their existing profile — no re-analysis. Regenerate any time for fresh angles."
        cta="Write the roasts"
        regenerateLabel="New roasts"
      >
        {(a) => (
          <>
            <ol className="grid gap-4 md:grid-cols-2">
              {a.data.roasts.map((r, i) => (
                <li key={i} className="flex flex-col rounded-xl bg-ink p-5 text-paper">
                  <span className="label-mono text-paper/60">{ROAST_CATEGORY[r.category] ?? r.category}</span>
                  <p className="mt-2 flex-1 font-display text-2xl leading-snug">{r.roast}</p>
                  <div className="mt-4 flex flex-wrap items-center justify-between gap-2 text-xs text-paper/60">
                    <span className="min-w-0 flex-1">Based on: {r.based_on}</span>
                    <EvidenceButton dark ids={Array.from(new Set([...r.message_ids, ...idsFor(r.observation_ids, index)])).slice(0, 10)} title={r.roast} />
                  </div>
                </li>
              ))}
            </ol>
            {a.data.roasts.length === 0 && (
              <EmptyState title="No roasts survived the safety check">Regenerate to try different angles.</EmptyState>
            )}
            {a.data.roasts.length > 0 && (
              <Button
                variant="secondary"
                size="sm"
                className="mt-4"
                onClick={() => copy(`Roasting ${name} (Groupchat Gazette):\n\n${a.data.roasts.map((r) => `• ${r.roast}`).join("\n")}`)}
              >
                {copied ? "Copied" : "Copy roasts to share"}
              </Button>
            )}
          </>
        )}
      </AnalysisPanel>
    </section>
  );
}

const MATCH_SLOTS: { key: keyof Matches; label: string }[] = [
  { key: "best", label: "Best match" },
  { key: "second", label: "Runner-up" },
  { key: "funniest", label: "Funniest match" },
  { key: "villain", label: "Villain equivalent" },
  { key: "contrast", label: "Total opposite" },
];

function CharacterMatches({ pid, name, config }: { pid: string; name: string; config: AnalysisConfig }) {
  const { chat } = useChat();
  const [category, setCategory] = useState<MatchCategory>("all");
  const analysis = useAnalysis<Matches>(chat.id, "matches", `${pid}:${category}`, {
    kind: "matches",
    participant_id: pid,
    category,
    config,
  });
  return (
    <section>
      <div className="mb-5 flex flex-wrap items-end justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h3 className="font-display text-3xl">Fictional twins</h3>
            <KindTag kind="interpretation" />
          </div>
          <p className="mt-1 text-sm text-ink-2">Chosen from a curated catalogue of well-known characters. Scores are for fun, not science.</p>
        </div>
        <Select
          ariaLabel="Character universe"
          value={category}
          onChange={setCategory}
          options={[
            { value: "all", label: "All universes" },
            { value: "anime", label: "Anime" },
            { value: "superhero", label: "Superheroes" },
            { value: "sitcom", label: "Sitcoms" },
            { value: "fantasy", label: "Fantasy" },
            { value: "horror", label: "Horror" },
            { value: "school_drama", label: "School drama" },
          ]}
        />
      </div>
      <AnalysisPanel
        analysis={analysis}
        title={`Find ${name}'s fictional twins`}
        description="Matches genuine behavioural resemblance first, entertainment second."
        cta="Find matches"
      >
        {(a) => (
          <ul className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {MATCH_SLOTS.map(({ key, label }) => {
              const m = a.data[key];
              return (
                <li key={key} className={cx("rounded-xl border border-line bg-card p-5", key === "best" && "lg:col-span-1 lg:row-span-2")}>
                  <p className="label-mono text-muted">{label}</p>
                  <p className="mt-2 font-display text-3xl leading-tight">{m.character.name}</p>
                  <p className="text-sm text-muted">{m.character.franchise}</p>
                  <div className="mt-3 flex items-center gap-2" aria-label={`Resemblance ${m.resemblance} out of 100`}>
                    <span className="h-1.5 flex-1 rounded-full bg-paper-2">
                      <span className="block h-full rounded-full bg-accent" style={{ width: `${m.resemblance}%` }} />
                    </span>
                    <span className="tabular text-xs text-ink-2">{m.resemblance}</span>
                  </div>
                  <p className="mt-3 text-sm text-ink-2">{m.explanation}</p>
                  {key !== "contrast" && m.similarities.length > 0 && (
                    <ul className="mt-3 list-disc space-y-1 pl-4 text-sm">
                      {m.similarities.slice(0, 3).map((s) => (
                        <li key={s}>{s}</li>
                      ))}
                    </ul>
                  )}
                  {m.differences.length > 0 && (
                    <p className="mt-3 text-xs text-muted">
                      <span className="font-medium">{key === "contrast" ? "Why they're opposites:" : "Where it breaks down:"}</span>{" "}
                      {m.differences.slice(0, 2).join(" ")}
                    </p>
                  )}
                </li>
              );
            })}
          </ul>
        )}
      </AnalysisPanel>
    </section>
  );
}

function ConfigPanel({ config, onChange }: { config: AnalysisConfig; onChange: (c: AnalysisConfig) => void }) {
  return (
    <details className="rounded-xl border border-line bg-card px-4 py-3 text-sm">
      <summary className="cursor-pointer font-medium">Analysis settings</summary>
      <div className="mt-4 grid gap-4 sm:grid-cols-2">
        <Field label="Tone">
          <Select
            value={config.tone}
            onChange={(tone) => onChange({ ...config, tone })}
            options={[
              { value: "unfiltered", label: "Unfiltered" },
              { value: "balanced", label: "Balanced" },
              { value: "comedic", label: "Comedic" },
              { value: "analytical", label: "Analytical" },
            ]}
            className="w-full"
          />
        </Field>
        <Field label="Depth" hint="Deeper reads more of a long chat (more AI calls).">
          <Select
            value={config.depth}
            onChange={(depth) => onChange({ ...config, depth })}
            options={[
              { value: "quick", label: "Quick" },
              { value: "deep", label: "Deep" },
              { value: "extreme", label: "Extreme" },
            ]}
            className="w-full"
          />
        </Field>
        <Field label="Character matching">
          <Select
            value={config.character_matching}
            onChange={(character_matching) => onChange({ ...config, character_matching })}
            options={[
              { value: "balanced", label: "Balanced" },
              { value: "accurate", label: "Accurate" },
              { value: "comedic", label: "Comedic" },
            ]}
            className="w-full"
          />
        </Field>
      </div>
    </details>
  );
}

export function PersonPage() {
  const { pid } = useParams<{ pid: string }>();
  const { chat, byId } = useChat();
  const person = byId[pid];
  const [config, setConfig] = useState<AnalysisConfig>(DEFAULT_CONFIG);
  const profile = useAnalysis<Profile>(chat.id, "profile", pid, { kind: "profile", participant_id: pid, config });
  const behaviour = useArtifact<Behaviour>(chat.id, "behaviour", pid, profile.state === "ready");

  if (!person) {
    return (
      <div className="mx-auto max-w-6xl px-5 py-16">
        <EmptyState title="Person not found" />
      </div>
    );
  }
  const used = profile.artifact?.config;
  const stale = used && (used.tone !== config.tone || used.depth !== config.depth);

  return (
    <div className="mx-auto max-w-6xl px-5 py-10">
      <div className="mb-8 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-4">
          <Avatar participant={person} size={52} />
          <div>
            <p className="font-display text-3xl leading-tight">{person.name}</p>
            <p className="tabular text-sm text-muted">{count(person.message_count, "message")} in this chat</p>
          </div>
        </div>
        <div className="w-full sm:w-80">
          {!SHOWCASE && <ConfigPanel config={config} onChange={setConfig} />}
          {stale && (
            <Button size="sm" className="mt-2" onClick={() => profile.run()}>
              Re-run profile with these settings
            </Button>
          )}
        </div>
      </div>

      <AnalysisPanel
        analysis={profile}
        figure={{ caption: "Profile", drawing: <ProfileDrawing /> }}
        title={`Analyse ${person.name}`}
        description={
          <>
            Reads the whole conversation, extracts specific behavioural patterns with evidence, verifies them, then writes the
            profile. Takes a minute or two for long chats.
          </>
        }
        cta={`Analyse ${person.name}`}
      >
        {(a) => <ProfileView profile={a.data} behaviour={behaviour.artifact?.data} />}
      </AnalysisPanel>

      {profile.state === "ready" && (
        <div className="mt-16 space-y-16">
          {behaviour.artifact && (
            <Observations
              behaviour={behaviour.artifact.data}
              coverage={behaviour.artifact.coverage as { windows_analysed: number; windows_total: number } | undefined}
            />
          )}
          <Roasts pid={pid} name={person.name} config={config} />
          <CharacterMatches pid={pid} name={person.name} config={config} />
          <div className="rounded-xl border border-line px-5 py-4 text-sm">
            <Link href={`/chat/${chat.id}/wrapped?p=${pid}`} className="font-medium text-accent-ink hover:underline">
              See {person.name}&apos;s personal Wrapped →
            </Link>
          </div>
        </div>
      )}
    </div>
  );
}
