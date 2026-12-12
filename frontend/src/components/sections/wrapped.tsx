"use client";

import { useSearchParams } from "next/navigation";
import { useState, type ReactNode } from "react";

import { api } from "@/lib/api";
import { useAnalysis, useAsync } from "@/lib/hooks";
import { DEFAULT_CONFIG, type ChatStats, type GroupWrapped, type IndividualWrapped } from "@/lib/types";

import { ColumnChart } from "../charts";
import { useChat } from "../chat-context";
import { EvidenceButton } from "../evidence";
import { ParcelDrawing } from "../glyphs";
import { AnalysisPanel } from "../generate";
import { KindTag, Segmented, Select, Skeleton, formatDate, formatNumber, hourLabel, count } from "../ui";

function caption(captions: { stat_key: string; caption: string }[], key: string) {
  return captions.find((c) => c.stat_key === key)?.caption;
}

function Slide({ kicker, big, sub, note, tone = "paper" }: { kicker: string; big: ReactNode; sub?: ReactNode; note?: string; tone?: "paper" | "ink" | "accent" }) {
  const tones = {
    paper: "bg-card border border-line text-ink",
    ink: "bg-ink text-paper",
    accent: "bg-accent text-white",
  };
  return (
    <div className={`flex min-h-56 flex-col justify-between rounded-2xl p-6 ${tones[tone]}`}>
      <p className="label-mono opacity-70">{kicker}</p>
      <div className="mt-6">
        <div className="font-mono text-[44px] font-medium leading-none tracking-[-0.05em]">{big}</div>
        {sub && <div className="mt-3 text-sm opacity-80">{sub}</div>}
      </div>
      {note && <p className="mt-5 font-display text-xl italic leading-snug">{note}</p>}
    </div>
  );
}

const ERA_LEVEL: Record<string, string> = { peak: "Peak era", active: "Active era", quiet: "Quiet era", dormant: "Dormant" };

function GroupWrappedView({ w, facts, stats }: { w: GroupWrapped; facts: Record<string, unknown>; stats: ChatStats }) {
  const { nameOfRef } = useChat();
  const night = facts.night_owl as { participant: string; messages_after_midnight: number } | null;
  const active = facts.most_active as { participant: string; messages: number };
  const starter = facts.conversation_starter as { participant: string; starts: number };
  return (
    <div className="space-y-14">
      <header className="rounded-3xl bg-ink px-6 py-12 text-paper sm:px-10">
        <p className="label-mono text-paper/60">
          Chat Wrapped · {formatDate(stats.first_message_at, { month: "short", year: "numeric" })} – {formatDate(stats.last_message_at, { month: "short", year: "numeric" })}
        </p>
        <h2 className="mt-4 max-w-3xl font-display text-5xl leading-[1.02] sm:text-6xl">{w.headline}</h2>
        <p className="mt-5 max-w-2xl text-lg text-paper/80">{w.year_in_one_sentence}</p>
      </header>

      <section>
        <div className="mb-4 flex items-center gap-2">
          <h3 className="font-display text-3xl">The year in numbers</h3>
          <KindTag kind="measured" />
        </div>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          <Slide tone="accent" kicker="Messages sent" big={formatNumber(stats.total_messages)} sub={`across ${formatNumber(stats.active_days)} active days`} note={caption(w.stat_captions, "total_messages")} />
          <Slide kicker="Busiest day" big={stats.busiest_day ? formatDate(stats.busiest_day.day, { day: "numeric", month: "short" }) : "—"} sub={stats.busiest_day ? `${count(stats.busiest_day.count, "message")} in one day` : undefined} note={caption(w.stat_captions, "busiest_day")} />
          <Slide tone="ink" kicker="Peak hour" big={hourLabel(stats.busiest_hour)} sub="when the chat is loudest" note={caption(w.stat_captions, "busiest_hour")} />
          <Slide kicker="Longest streak" big={count(stats.longest_streak_days, "day")} sub="in a row without silence" note={caption(w.stat_captions, "longest_streak")} />
          <Slide kicker="Emoji of the year" big={stats.top_emojis[0]?.key ?? "—"} sub={stats.top_emojis[0] ? `used ${count(stats.top_emojis[0].count, "time")}` : "no emojis at all"} note={caption(w.stat_captions, "top_emoji")} />
          <Slide kicker="Phrase of the year" big={stats.top_phrases[0] ? <span className="font-display text-4xl font-normal">“{stats.top_phrases[0].phrase}”</span> : <span className="font-display text-3xl font-normal">No repeat phrase</span>} sub={stats.top_phrases[0] ? `${count(stats.top_phrases[0].count, "time")}` : undefined} note={caption(w.stat_captions, "top_phrase")} />
          {active && <Slide kicker="Most messages" big={<span className="font-display text-[44px] font-normal tracking-[-0.02em]">{nameOfRef(active.participant)}</span>} sub={`${count(active.messages, "message")}`} note={caption(w.stat_captions, "most_active")} />}
          {night && <Slide tone="ink" kicker="Night owl" big={<span className="font-display text-[44px] font-normal tracking-[-0.02em]">{nameOfRef(night.participant)}</span>} sub={`${count(night.messages_after_midnight, "message")} between midnight and 5am`} note={caption(w.stat_captions, "night_owl")} />}
          {starter && <Slide kicker="Conversation starter" big={<span className="font-display text-[44px] font-normal tracking-[-0.02em]">{nameOfRef(starter.participant)}</span>} sub={`opened ${count(starter.starts, "conversation")}`} note={caption(w.stat_captions, "conversation_starter")} />}
        </div>
        <p className="mt-3 text-xs text-muted">Every number here is counted by code from your messages. The captions are AI-written.</p>
      </section>

      <section>
        <h3 className="mb-6 font-display text-3xl">The eras</h3>
        <ColumnChart
          title="Activity by month"
          data={stats.monthly.map((m) => ({
            label: new Date(`${m.month}-01`).toLocaleDateString("en-GB", { month: "long", year: "numeric" }),
            value: m.count,
            tick: m.month.endsWith("-01") ? m.month.slice(0, 4) : "",
          }))}
          height={120}
        />
        <ol className="mt-8 grid gap-4 md:grid-cols-2">
          {stats.eras.map((era, i) => {
            const named = w.era_names.find((e) => e.era_index === i);
            return (
              <li key={i} className="border-l-2 border-accent pl-4">
                <p className="tabular text-xs text-muted">
                  {formatDate(`${era.start_month}-01`, { month: "short", year: "numeric" })} – {formatDate(`${era.end_month}-01`, { month: "short", year: "numeric" })} ·{" "}
                  {ERA_LEVEL[era.level] ?? era.level} · {count(era.messages, "message")}
                </p>
                <p className="mt-1 font-display text-2xl">{named?.name ?? ERA_LEVEL[era.level]}</p>
                {named && <p className="mt-1 text-sm text-ink-2">{named.description}</p>}
              </li>
            );
          })}
        </ol>
      </section>

      <section className="grid gap-12 lg:grid-cols-2">
        <div>
          <h3 className="mb-5 font-display text-3xl">What you talked about</h3>
          <ul className="space-y-5">
            {w.topic_highlights.map((t, i) => (
              <li key={i}>
                <p className="font-medium">{t.title}</p>
                <p className="mt-1 text-ink-2">{t.description}</p>
                <div className="mt-2">
                  <EvidenceButton ids={t.message_ids} title={t.title} />
                </div>
              </li>
            ))}
          </ul>
        </div>
        <div>
          <h3 className="mb-5 font-display text-3xl">Moments</h3>
          <ul className="space-y-5">
            {w.memorable_moments.map((t, i) => (
              <li key={i}>
                <p className="font-medium">{t.title}</p>
                <p className="mt-1 text-ink-2">{t.description}</p>
                <div className="mt-2">
                  <EvidenceButton ids={t.message_ids} title={t.title} />
                </div>
              </li>
            ))}
          </ul>
        </div>
      </section>

      <section>
        <h3 className="mb-5 font-display text-3xl">Everyone&apos;s year</h3>
        <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {w.individual_highlights.map((h, i) => (
            <li key={i} className="rounded-xl border border-line bg-card p-5">
              <p className="text-xs text-muted">{h.participants.map(nameOfRef).join(", ")}</p>
              <p className="mt-1 font-medium">{h.title}</p>
              <p className="mt-1 text-sm text-ink-2">{h.description}</p>
              <div className="mt-2">
                <EvidenceButton ids={h.message_ids} title={h.title} />
              </div>
            </li>
          ))}
        </ul>
      </section>

      <p className="rounded-2xl bg-accent-soft px-6 py-8 text-center font-display text-3xl leading-snug">{w.group_identity_line}</p>
    </div>
  );
}

function IndividualWrappedView({ w, pid, stats }: { w: IndividualWrapped; pid: string; stats: ChatStats }) {
  const p = stats.participants.find((x) => x.participant_id === pid);
  if (!p) return null;
  return (
    <div className="space-y-10">
      <header className="rounded-3xl bg-ink px-6 py-10 text-paper sm:px-10">
        <p className="label-mono text-paper/60">{p.name}&apos;s Wrapped</p>
        <h2 className="mt-3 max-w-3xl font-display text-5xl leading-[1.02]">{w.headline}</h2>
        <p className="mt-4 max-w-2xl text-lg text-paper/80">{w.one_sentence}</p>
      </header>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <Slide tone="accent" kicker="Messages" big={formatNumber(p.messages)} sub={`${Math.round(p.share * 100)}% of the chat`} note={caption(w.stat_captions, "messages")} />
        <Slide kicker="Peak hour" big={hourLabel(p.busiest_hour)} note={caption(w.stat_captions, "busiest_hour")} />
        <Slide tone="ink" kicker="Top emoji" big={p.top_emojis[0]?.key ?? "—"} sub={p.top_emojis[0] ? `${count(p.top_emojis[0].count, "time")}` : "emoji-free"} note={caption(w.stat_captions, "top_emoji")} />
        <Slide kicker="Signature phrase" big={p.top_phrases[0] ? <span className="font-display text-4xl font-normal">“{p.top_phrases[0].phrase}”</span> : <span className="font-display text-3xl font-normal">No repeat phrase</span>} note={w.signature_phrase_comment} />
        <Slide kicker="Reply speed" big={p.median_reply_minutes != null ? `${p.median_reply_minutes} min` : "—"} sub="median time to reply" note={caption(w.stat_captions, "reply_speed")} />
        <Slide kicker="Conversations started" big={formatNumber(p.conversation_starts)} note={caption(w.stat_captions, "conversation_starts")} />
      </div>
      <ul className="grid gap-5 md:grid-cols-2">
        {w.highlights.map((h, i) => (
          <li key={i}>
            <p className="font-medium">{h.title}</p>
            <p className="mt-1 text-ink-2">{h.description}</p>
            <div className="mt-2">
              <EvidenceButton ids={h.message_ids} title={h.title} />
            </div>
          </li>
        ))}
      </ul>
      <p className="text-ink-2">{w.era_comment}</p>
    </div>
  );
}

function IndividualWrapped({ stats, initial }: { stats: ChatStats; initial: string }) {
  const { chat } = useChat();
  const [pid, setPid] = useState(initial);
  const person = chat.participants.find((p) => p.id === pid);
  const analysis = useAnalysis<IndividualWrapped>(chat.id, "wrapped_individual", pid, {
    kind: "wrapped_individual",
    participant_id: pid,
    config: DEFAULT_CONFIG,
  });
  return (
    <div>
      <div className="mb-6 flex items-center gap-3">
        <span className="text-sm text-muted">Whose year?</span>
        <Select ariaLabel="Person" value={pid} onChange={setPid} options={chat.participants.map((p) => ({ value: p.id, label: p.name }))} />
      </div>
      <AnalysisPanel
        analysis={analysis}
        figure={{ caption: "Their year", drawing: <ParcelDrawing /> }}
        title={`Wrap ${person?.name}'s year`}
        description="Uses their personality profile (created first if needed) plus their measured stats."
        cta="Create their Wrapped"
      >
        {(a) => <IndividualWrappedView w={a.data} pid={pid} stats={stats} />}
      </AnalysisPanel>
    </div>
  );
}

export function WrappedSection() {
  const { chat } = useChat();
  const params = useSearchParams();
  const initialPerson = params.get("p");
  const [mode, setMode] = useState<"group" | "individual">(initialPerson ? "individual" : "group");
  const stats = useAsync(() => api.stats(chat.id), [chat.id]);
  const group = useAnalysis<GroupWrapped>(chat.id, "wrapped_group", "", { kind: "wrapped_group" });

  return (
    <div className="mx-auto max-w-6xl px-5 py-10">
      <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="label-mono text-muted">Module D</p>
          <h2 className="font-display text-4xl">Chat Wrapped</h2>
        </div>
        <Segmented
          label="Wrapped type"
          value={mode}
          onChange={setMode}
          options={[
            { value: "group", label: "Group" },
            { value: "individual", label: "Individual" },
          ]}
        />
      </div>
      {!stats.data ? (
        <Skeleton lines={4} />
      ) : mode === "group" ? (
        <AnalysisPanel
          analysis={group}
          figure={{ caption: "The year", drawing: <ParcelDrawing /> }}
          title="Wrap up the chat"
          description="Numbers are counted by code; the AI only writes the story around them."
          cta="Create Group Wrapped"
        >
          {(a) => <GroupWrappedView w={a.data} facts={(a.facts as Record<string, unknown>) ?? {}} stats={stats.data!} />}
        </AnalysisPanel>
      ) : (
        <IndividualWrapped stats={stats.data} initial={initialPerson && chat.participants.some((p) => p.id === initialPerson) ? initialPerson : chat.participants[0].id} />
      )}
    </div>
  );
}
