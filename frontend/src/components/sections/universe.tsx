"use client";

import { useCallback, useEffect, useMemo, useState } from "react";

import { api, sha256Prefix } from "@/lib/api";
import { useAnalysis, useAsync, useJob } from "@/lib/hooks";
import type { CastMember, Duo, ImageInfo, StoryTone, Universe, UniverseKind, UniverseOptions } from "@/lib/types";

import { useChat } from "../chat-context";
import { EvidenceButton } from "../evidence";
import { ClapperDrawing, UniverseGlyph } from "../glyphs";
import { SHOWCASE } from "@/lib/showcase";

import { AnalysisPanel, JobError } from "../generate";
import { Button, Segmented, Spinner, cx } from "../ui";

const UNIVERSES: { key: UniverseKind; label: string; blurb: string }[] = [
  { key: "anime", label: "Anime", blurb: "Power systems, rivalries, named attacks" },
  { key: "superhero", label: "Superhero universe", blurb: "Origins, powers, a nemesis" },
  { key: "sitcom", label: "Sitcom", blurb: "A hangout, running gags, cold opens" },
  { key: "fantasy", label: "Fantasy kingdom", blurb: "Houses, quests, prophecies" },
  { key: "horror", label: "Horror movie", blurb: "Who survives, and why" },
  { key: "school_drama", label: "School drama", blurb: "Cliques, clubs, exams, gossip" },
  { key: "custom", label: "Custom", blurb: "Describe any world you like" },
];
const TONES: { value: StoryTone; label: string }[] = [
  { value: "comedy", label: "Comedy" },
  { value: "drama", label: "Drama" },
  { value: "dark_comedy", label: "Dark comedy" },
  { value: "epic", label: "Epic" },
  { value: "balanced", label: "Balanced" },
];

function useUniverseKey(opts: UniverseOptions) {
  const desc = (opts.custom_description ?? "").trim();
  const [hash, setHash] = useState<{ desc: string; h: string } | null>(null);
  const isCustom = opts.universe === "custom";
  useEffect(() => {
    if (!isCustom) return;
    let alive = true;
    sha256Prefix(desc).then((h) => alive && setHash({ desc, h }));
    return () => {
      alive = false;
    };
  }, [isCustom, desc]);
  if (!isCustom) return `${opts.universe}:${opts.tone}`;
  // Until the hash for the current description is ready, fall back to a key that matches nothing.
  return hash && hash.desc === desc ? `custom:${opts.tone}:${hash.h}` : `custom:${opts.tone}:pending`;
}

function useImages(chatId: string, universeKey: string) {
  const { data, reload } = useAsync(() => api.images(chatId, universeKey), [chatId, universeKey]);
  const byTarget = useMemo(() => Object.fromEntries((data?.images ?? []).map((i: ImageInfo) => [i.target, i])), [data]);
  return { byTarget, reload };
}

/** Worlds the sample chat has ready-made results for. */
const SHOWCASE_UNIVERSES = ["anime", "sitcom"];

function ImageSlot({
  chatId,
  universeKey,
  target,
  refId,
  image,
  onDone,
  aspect,
  label,
}: {
  chatId: string;
  universeKey: string;
  target: "portrait" | "poster" | "episode";
  refId?: string;
  image?: ImageInfo;
  onDone: () => void;
  aspect: string;
  label: string;
}) {
  const job = useJob(onDone);
  const generate = () => job.start(() => api.startImage(chatId, { universe_key: universeKey, target, ref: refId }));
  if (SHOWCASE) return null;
  // Artwork is optional: until it exists, the slot is a slim bar so the writing stays in front.
  if (!image && !job.running && !job.failed && !job.error) {
    return (
      <div className="flex flex-wrap items-center justify-between gap-2 bg-screen-2 px-5 py-3">
        <span className="text-xs text-screen-muted">{label}</span>
        <Button size="sm" variant="screen" onClick={generate}>
          Generate artwork
        </Button>
      </div>
    );
  }
  return (
    <div className={cx("relative overflow-hidden bg-screen-2", aspect)}>
      {image && !job.running ? (
        // eslint-disable-next-line @next/next/no-img-element
        <img src={api.imageUrl(chatId, image.id)} alt={label} className="h-full w-full object-cover" />
      ) : (
        <div className="flex h-full w-full flex-col items-center justify-center gap-3 p-4 text-center">
          {job.running ? (
            <span className="flex items-center gap-2 text-sm text-screen-muted">
              <Spinner /> Painting…
            </span>
          ) : (
            <>
              <span className="text-xs text-screen-muted">{label}</span>
              <Button size="sm" variant="screen" onClick={generate}>
                Generate artwork
              </Button>
            </>
          )}
        </div>
      )}
      {image && !job.running && (
        <button
          onClick={generate}
          className="absolute right-2 top-2 rounded-full bg-black/60 px-2.5 py-1 text-[11px] text-white opacity-0 transition-opacity hover:bg-black/80 focus:opacity-100 group-hover:opacity-100"
        >
          Redraw
        </button>
      )}
      {(job.failed || job.error) && (
        <div className="absolute inset-x-2 bottom-2">
          <JobError
            dark
            code={job.failed?.error_code ?? job.error?.code}
            message={job.failed?.error_message ?? job.error?.message}
          />
        </div>
      )}
    </div>
  );
}

function CharacterCard({
  m,
  chatId,
  universeKey,
  image,
  onImage,
}: {
  m: CastMember;
  chatId: string;
  universeKey: string;
  image?: ImageInfo;
  onImage: () => void;
}) {
  const { nameOfRef } = useChat();
  const evidenceIds = Array.from(new Set(m.evidence.flatMap((e) => e.message_ids))).slice(0, 12);
  return (
    <article className="group flex flex-col overflow-hidden rounded-2xl border border-screen-line bg-screen">
      <ImageSlot
        chatId={chatId}
        universeKey={universeKey}
        target="portrait"
        refId={m.participant}
        image={image}
        onDone={onImage}
        aspect="aspect-[3/4]"
        label={`Portrait of ${m.character_name}`}
      />
      <div className="flex flex-1 flex-col p-5">
        <p className="label-mono text-screen-muted">{m.role_label}</p>
        <h4 className="mt-1 font-display text-3xl leading-tight text-screen-ink">{m.character_name}</h4>
        <p className="text-sm text-screen-muted">played by {nameOfRef(m.participant)}</p>
        <p className="mt-3 text-sm italic text-screen-ink">“{m.catchphrase}”</p>
        <dl className="mt-4 space-y-3 text-sm">
          {[
            ["Archetype", m.archetype],
            ["Superpower", m.superpower],
            ["Weakness", m.weakness],
            ["Signature move", m.signature_move],
            ["Arc", m.character_arc],
          ].map(([k, v]) => (
            <div key={k}>
              <dt className="label-mono text-screen-muted">{k}</dt>
              <dd className="text-screen-ink/90">{v}</dd>
            </div>
          ))}
        </dl>
        <details className="mt-4 text-sm text-screen-muted">
          <summary className="cursor-pointer hover:text-screen-ink">Why this casting</summary>
          <p className="mt-2 text-screen-ink/90">{m.explanation}</p>
          <ul className="mt-2 list-disc space-y-1 pl-4">
            {m.evidence.map((e, i) => (
              <li key={i}>{e.observation}</li>
            ))}
          </ul>
        </details>
        <div className="mt-auto pt-4">
          <EvidenceButton dark ids={evidenceIds} title={`${nameOfRef(m.participant)} as ${m.character_name}`} />
        </div>
      </div>
    </article>
  );
}

const DUOS: { key: keyof Omit<Universe["cast"]["compatibility"], "antagonist_candidates">; label: string }[] = [
  { key: "best_duo", label: "Best duo" },
  { key: "funniest_duo", label: "Funniest duo" },
  { key: "rival_duo", label: "Rival duo" },
  { key: "best_team", label: "Best team" },
  { key: "unlikely_alliance", label: "Unlikely alliance" },
  { key: "chaos_combination", label: "Chaos combination" },
];

function DuoCard({ d, label }: { d: Duo; label: string }) {
  const { nameOfRef } = useChat();
  return (
    <li className="rounded-xl border border-screen-line p-4">
      <p className="label-mono text-screen-muted">{label}</p>
      <p className="mt-1 font-display text-xl text-screen-ink">{d.participants.map(nameOfRef).join(" + ")}</p>
      <p className="text-sm text-screen-ink/80">{d.label}</p>
      <p className="mt-2 text-sm text-screen-muted">{d.reason}</p>
      <div className="mt-3">
        <EvidenceButton dark ids={d.message_ids} title={`${label}: ${d.label}`} />
      </div>
    </li>
  );
}

function UniverseView({ u, payload, universeKey }: { u: Universe; payload: Record<string, unknown>; universeKey: string }) {
  const { chat, nameOfRef } = useChat();
  const images = useImages(chat.id, universeKey);
  const label = String(payload.universe_label ?? "universe");
  const cameos = (payload.cameos as string[] | undefined) ?? [];
  const [copied, setCopied] = useState(false);
  const c = u.cast;
  const share = async () => {
    const text = [
      `OUR GROUP AS ${label.toUpperCase()}: ${c.series_title}`,
      c.tagline,
      "",
      ...c.cast.map((m) => `${nameOfRef(m.participant)} — ${m.character_name}, ${m.role_label}`),
      "",
      "Made with Groupchat Gazette",
    ].join("\n");
    await navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  };

  return (
    <div className="space-y-16">
      <section className="grid items-center gap-10 lg:grid-cols-[1.1fr_0.9fr]">
        <div>
          <p className="label-mono text-screen-muted">
            Your group as {label === "anime" ? "an" : "a"} {label}
          </p>
          <h2 className="mt-4 font-display text-6xl leading-[0.95] text-screen-ink sm:text-7xl">{c.series_title}</h2>
          <p className="mt-5 max-w-xl font-display text-2xl italic text-screen-ink/80">{c.tagline}</p>
          <dl className="mt-8 grid max-w-xl grid-cols-2 gap-5 text-sm">
            <div>
              <dt className="label-mono text-screen-muted">Genre</dt>
              <dd className="text-screen-ink">{c.genre}</dd>
            </div>
            <div>
              <dt className="label-mono text-screen-muted">Setting</dt>
              <dd className="text-screen-ink">{c.setting}</dd>
            </div>
            <div className="col-span-2">
              <dt className="label-mono text-screen-muted">Group identity</dt>
              <dd className="text-screen-ink">{c.group_identity}</dd>
            </div>
          </dl>
          {c.world_terms.length > 0 && (
            <ul className="mt-6 flex flex-wrap gap-2">
              {c.world_terms.map((t) => (
                <li key={t} className="rounded-full border border-screen-line px-3 py-1 text-xs text-screen-muted">
                  {t}
                </li>
              ))}
            </ul>
          )}
          <div className="mt-8 flex flex-wrap gap-3">
            <Button variant="screen" size="sm" onClick={share}>
              {copied ? "Copied" : "Copy cast list"}
            </Button>
            {images.byTarget.poster && (
              <a
                href={api.imageUrl(chat.id, images.byTarget.poster.id)}
                download={`${c.series_title}.png`}
                className="inline-flex h-8 items-center rounded-full border border-screen-line px-3.5 text-sm text-screen-ink hover:border-screen-muted"
              >
                Download poster
              </a>
            )}
          </div>
        </div>
        <div className="group mx-auto w-full max-w-sm overflow-hidden rounded-2xl border border-screen-line">
          <ImageSlot
            chatId={chat.id}
            universeKey={universeKey}
            target="poster"
            image={images.byTarget.poster}
            onDone={images.reload}
            aspect="aspect-[2/3]"
            label="Cast poster (optional, uses image generation)"
          />
        </div>
      </section>

      <section>
        <h3 className="mb-6 font-display text-4xl text-screen-ink">The cast</h3>
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {c.cast.map((m) => (
            <CharacterCard
              key={m.participant}
              m={m}
              chatId={chat.id}
              universeKey={universeKey}
              image={images.byTarget[`portrait:${m.participant}`]}
              onImage={images.reload}
            />
          ))}
        </div>
        {cameos.length > 0 && (
          <p className="mt-4 text-sm text-screen-muted">Cameos (too few messages to cast): {cameos.map(nameOfRef).join(", ")}</p>
        )}
      </section>

      <section>
        <h3 className="mb-6 font-display text-4xl text-screen-ink">Chemistry</h3>
        <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {DUOS.map(({ key, label: l }) => (
            <DuoCard key={key} d={c.compatibility[key]} label={l} />
          ))}
        </ul>
        {c.compatibility.antagonist_candidates.length > 0 && (
          <div className="mt-6 rounded-xl border border-screen-line p-4">
            <p className="label-mono text-screen-muted">Most entertaining antagonist candidates</p>
            <ul className="mt-2 space-y-1.5 text-sm text-screen-ink/90">
              {c.compatibility.antagonist_candidates.map((a, i) => (
                <li key={i}>
                  <span className="font-medium text-screen-ink">{nameOfRef(a.participant)}</span> — {a.reason}
                </li>
              ))}
            </ul>
          </div>
        )}
      </section>

      <section>
        <p className="label-mono text-screen-muted">Season one</p>
        <h3 className="mt-2 font-display text-4xl text-screen-ink">{c.series_title}</h3>
        <div className="mt-6 grid gap-8 lg:grid-cols-3">
          {[
            ["The story", u.story.plot_summary],
            ["Main conflict", u.story.main_conflict],
            ["Season arc", u.story.season_arc],
          ].map(([k, v]) => (
            <div key={k}>
              <p className="label-mono text-screen-muted">{k}</p>
              <p className="mt-2 text-screen-ink/90">{v}</p>
            </div>
          ))}
        </div>
        <ol className="mt-10 space-y-4">
          {u.story.episodes.map((ep) => (
            <li
              key={ep.number}
              className="group grid overflow-hidden rounded-2xl border border-screen-line md:grid-cols-[14px_18rem_1fr_14px]"
            >
              <span className="filmstrip-edge hidden border-r border-dashed border-screen-line md:block" aria-hidden />
              <ImageSlot
                chatId={chat.id}
                universeKey={universeKey}
                target="episode"
                refId={String(ep.number)}
                image={images.byTarget[`episode:${ep.number}`]}
                onDone={images.reload}
                aspect="aspect-video md:aspect-auto md:h-full min-h-40"
                label={`Episode ${ep.number} cover`}
              />
              <div className="p-5">
                <p className="tabular text-xs text-screen-muted">Episode {ep.number}</p>
                <h4 className="mt-1 font-display text-2xl text-screen-ink">{ep.title}</h4>
                <p className="mt-2 text-screen-ink/85">{ep.description}</p>
                <p className="mt-3 text-sm text-screen-muted">
                  Featuring {ep.featured.map(nameOfRef).join(", ")} ·{" "}
                  <span className="italic">Inspired by: {ep.inspired_by}</span>
                </p>
                <div className="mt-3">
                  <EvidenceButton dark ids={ep.message_ids} title={`What inspired “${ep.title}”`} />
                </div>
              </div>
              <span className="filmstrip-edge hidden border-l border-dashed border-screen-line md:block" aria-hidden />
            </li>
          ))}
        </ol>
        <div className="mt-10 grid gap-6 md:grid-cols-2">
          <div className="rounded-2xl bg-screen-2 p-6">
            <p className="label-mono text-screen-muted">Season finale</p>
            <p className="mt-2 font-display text-3xl text-screen-ink">{u.story.finale_title}</p>
            <p className="mt-3 text-screen-ink/85">{u.story.finale}</p>
          </div>
          <div className="rounded-2xl border border-dashed border-screen-line p-6">
            <p className="label-mono text-screen-muted">Post-credit scene</p>
            <p className="mt-3 italic text-screen-ink/85">{u.story.post_credit_scene}</p>
          </div>
        </div>
      </section>
      <p className="text-xs text-screen-muted">
        Fiction inspired by real patterns in your chat. None of these events happened. Artwork shows original characters, not real
        people.
      </p>
    </div>
  );
}

export function UniverseSection() {
  const { chat } = useChat();
  const [opts, setOpts] = useState<UniverseOptions>({ universe: "anime", tone: "comedy", custom_description: "" });
  const [draft, setDraft] = useState("");
  const key = useUniverseKey(opts);
  const request = useMemo(
    () => ({
      kind: "universe",
      universe: { ...opts, custom_description: opts.universe === "custom" ? opts.custom_description : null },
    }),
    [opts],
  );
  const analysis = useAnalysis<Universe>(
    chat.id,
    "universe",
    key,
    request,
    opts.universe !== "custom" || !!opts.custom_description,
  );
  const applyCustom = useCallback(() => setOpts((o) => ({ ...o, custom_description: draft.trim() })), [draft]);

  return (
    <div className="bg-screen text-screen-ink">
      <div className="mx-auto max-w-6xl px-5 py-12">
        <p className="label-mono text-screen-muted">Universe</p>
        <h2 className="mt-2 font-display text-5xl">What if your group were fiction?</h2>
        <p className="mt-3 max-w-2xl text-screen-muted">
          Pick a world. Everyone gets cast — comparatively, as one ensemble — with powers, flaws and arcs drawn from how they
          actually talk.
        </p>

        <div className="mt-8 grid gap-2 sm:grid-cols-3 lg:grid-cols-7" role="radiogroup" aria-label="Universe">
          {UNIVERSES.filter((u) => !SHOWCASE || SHOWCASE_UNIVERSES.includes(u.key)).map((u) => (
            <button
              key={u.key}
              role="radio"
              aria-checked={opts.universe === u.key}
              onClick={() => setOpts((o) => ({ ...o, universe: u.key }))}
              className={cx(
                "rounded-xl border p-3 text-left transition-colors",
                opts.universe === u.key ? "border-screen-ink bg-screen-2" : "border-screen-line hover:border-screen-muted",
              )}
            >
              <UniverseGlyph kind={u.key} className="mb-2 h-8 w-8 text-screen-ink" />
              <span className="block text-sm font-medium">{u.label}</span>
              <span className="mt-0.5 block text-[11px] leading-snug text-screen-muted">{u.blurb}</span>
            </button>
          ))}
        </div>
        {!SHOWCASE && <div className="mt-4 flex flex-wrap items-center gap-3">
          <span className="label-mono text-screen-muted">Tone</span>
          <div className="[&_[role=radiogroup]]:border-screen-line [&_[role=radiogroup]]:bg-screen-2 [&_button]:text-screen-muted [&_button[aria-checked=true]]:bg-screen-ink [&_button[aria-checked=true]]:text-screen">
            <Segmented
              label="Story tone"
              value={opts.tone}
              onChange={(tone) => setOpts((o) => ({ ...o, tone }))}
              options={TONES}
            />
          </div>
        </div>}
        {opts.universe === "custom" && (
          <div className="mt-4 max-w-2xl">
            <label htmlFor="custom-universe" className="label-mono text-screen-muted">
              Describe your universe
            </label>
            <textarea
              id="custom-universe"
              value={draft}
              maxLength={400}
              onChange={(e) => setDraft(e.target.value)}
              placeholder="e.g. A 1970s Bollywood heist film set on a cruise ship"
              className="mt-2 h-24 w-full rounded-xl border border-screen-line bg-screen-2 p-3 text-sm text-screen-ink placeholder:text-screen-muted"
            />
            <Button size="sm" variant="screen" className="mt-2" disabled={draft.trim().length < 5} onClick={applyCustom}>
              Use this universe
            </Button>
          </div>
        )}

        <div className="mt-12">
          {opts.universe === "custom" && !opts.custom_description ? (
            <p className="text-sm text-screen-muted">Describe your custom universe above to continue.</p>
          ) : (
            <AnalysisPanel
              dark
              analysis={analysis}
              figure={{ caption: "Season one", drawing: <ClapperDrawing /> }}
              title="Cast your universe"
              description="Uses the group analysis (created automatically if needed), then casts everyone and writes a full season. Switching worlds later reuses the analysis."
              cta="Create this universe"
              regenerateLabel="Recast"
            >
              {(a) => <UniverseView u={a.data} payload={a as unknown as Record<string, unknown>} universeKey={key} />}
            </AnalysisPanel>
          )}
        </div>
      </div>
    </div>
  );
}
