"use client";

import Link from "next/link";

import { api } from "@/lib/api";
import { useAsync } from "@/lib/hooks";

import { BarList, ColumnChart, Heatmap } from "../charts";
import { Avatar, useChat } from "../chat-context";
import { Eyebrow, KindTag, Notice, Skeleton, formatDate, formatNumber, hourLabel, count } from "../ui";

function monthTick(m: string, i: number, total: number) {
  const [y, mo] = m.split("-");
  const every = Math.max(1, Math.ceil(total / 12));
  if (i % every !== 0) return "";
  return mo === "01" || i === 0 ? `${new Date(`${m}-01`).toLocaleDateString("en-GB", { month: "short" })} ’${y.slice(2)}` : new Date(`${m}-01`).toLocaleDateString("en-GB", { month: "short" });
}

export function Overview() {
  const { chat } = useChat();
  const stats = useAsync(() => api.stats(chat.id), [chat.id]);
  const usage = useAsync(() => api.usage(chat.id), [chat.id]);
  const s = stats.data;

  return (
    <div className="mx-auto max-w-6xl px-5 py-10">
      {chat.parse_report.warnings.length > 0 && (
        <div className="mb-8">
          <Notice tone="warn" title="Notes from reading your export">
            <ul className="list-disc space-y-0.5 pl-4">
              {chat.parse_report.warnings.map((w) => (
                <li key={w}>{w}</li>
              ))}
            </ul>
          </Notice>
        </div>
      )}

      <section className="grid gap-10 lg:grid-cols-[1fr_20rem]">
        <div>
          <div className="flex items-center gap-2">
            <Eyebrow>At a glance</Eyebrow>
            <KindTag kind="measured" />
          </div>
          {stats.loading && <Skeleton lines={4} className="mt-6" />}
          {stats.error && <Notice tone="error">{stats.error.message}</Notice>}
          {s && (
            <>
              <div className="mt-4 flex flex-wrap items-end gap-x-12 gap-y-6">
                <div>
                  <p className="font-mono text-6xl font-medium leading-none tracking-[-0.05em]">{formatNumber(s.total_messages)}</p>
                  <p className="mt-2 text-sm text-ink-2">messages over {formatNumber(s.span_days)} days</p>
                </div>
                <dl className="grid grid-cols-2 gap-x-10 gap-y-4 text-sm sm:grid-cols-4">
                  {[
                    ["Active days", formatNumber(s.active_days)],
                    ["Longest streak", count(s.longest_streak_days, "day")],
                    ["Busiest day", s.busiest_day ? `${formatDate(s.busiest_day.day)}` : "—"],
                    ["Peak hour", hourLabel(s.busiest_hour)],
                    ["Words", formatNumber(s.total_words)],
                    ["Emojis", formatNumber(s.total_emojis)],
                    ["Media shared", formatNumber(s.media_messages)],
                    ["Conversations", formatNumber(s.sessions_count)],
                  ].map(([k, v]) => (
                    <div key={k}>
                      <dt className="text-xs text-muted">{k}</dt>
                      <dd className="tabular mt-0.5 font-medium">{v}</dd>
                    </div>
                  ))}
                </dl>
              </div>

              <div className="mt-12 grid gap-12">
                <ColumnChart
                  title="Messages per month"
                  subtitle={`${formatDate(s.first_message_at)} – ${formatDate(s.last_message_at)}`}
                  data={s.monthly.map((m, i) => ({
                    label: new Date(`${m.month}-01`).toLocaleDateString("en-GB", { month: "long", year: "numeric" }),
                    value: m.count,
                    tick: monthTick(m.month, i, s.monthly.length),
                  }))}
                />
                <div className="grid gap-12 md:grid-cols-2">
                  <ColumnChart
                    title="Time of day"
                    subtitle="All messages by hour"
                    height={120}
                    data={s.hourly.map((v, h) => ({ label: `${hourLabel(h)}–${hourLabel((h + 1) % 24)}`, value: v, tick: h % 6 === 0 ? hourLabel(h) : "" }))}
                  />
                  <BarList
                    title="Who talks"
                    subtitle="Message volume — activity, not importance"
                    items={s.participants.map((p) => ({
                      label: p.name,
                      text: p.name,
                      value: p.messages,
                      note: `${Math.round(p.share * 100)}%`,
                    }))}
                  />
                </div>
                <Heatmap title="When the chat is alive" subtitle="Day of week × hour" grid={s.weekday_hour} />
                <div className="grid gap-10 md:grid-cols-2">
                  <div>
                    <p className="mb-3 font-medium">Most-used emojis</p>
                    <ul className="flex flex-wrap gap-2">
                      {s.top_emojis.slice(0, 14).map((e) => (
                        <li key={e.key} className="tabular flex items-center gap-1.5 rounded-full border border-line px-3 py-1 text-sm">
                          <span className="text-lg leading-none">{e.key}</span>
                          {formatNumber(e.count)}
                        </li>
                      ))}
                      {s.top_emojis.length === 0 && <li className="text-sm text-muted">No emojis — a serious group.</li>}
                    </ul>
                  </div>
                  <div>
                    <p className="mb-3 font-medium">Recurring phrases</p>
                    <ul className="space-y-1.5 text-sm">
                      {s.top_phrases.slice(0, 8).map((p) => (
                        <li key={p.phrase} className="flex justify-between gap-4 border-b border-line/60 pb-1.5">
                          <span className="truncate">“{p.phrase}”</span>
                          <span className="tabular shrink-0 text-muted">{formatNumber(p.count)}×</span>
                        </li>
                      ))}
                      {s.top_phrases.length === 0 && <li className="text-muted">Not enough repetition yet.</li>}
                    </ul>
                  </div>
                </div>
              </div>
            </>
          )}
        </div>

        <aside className="space-y-8">
          <div>
            <Eyebrow className="mb-3">The cast</Eyebrow>
            <ul className="space-y-1">
              {chat.participants.map((p) => (
                <li key={p.id}>
                  <Link
                    href={`/chat/${chat.id}/people/${p.id}`}
                    className="flex items-center gap-3 rounded-lg px-2 py-2 hover:bg-paper-2"
                  >
                    <Avatar participant={p} />
                    <span className="min-w-0 flex-1">
                      <span className="block truncate text-sm font-medium">{p.name}</span>
                      <span className="tabular text-xs text-muted">{count(p.message_count, "message")}</span>
                    </span>
                    <span aria-hidden className="text-muted">
                      →
                    </span>
                  </Link>
                </li>
              ))}
            </ul>
          </div>
          <div className="rounded-xl border border-line p-4 text-sm">
            <p className="font-medium">Where to start</p>
            <ul className="mt-2 space-y-1.5 text-ink-2">
              <li>
                <Link className="text-accent-ink hover:underline" href={`/chat/${chat.id}/people`}>
                  Read someone&apos;s personality profile
                </Link>
              </li>
              <li>
                <Link className="text-accent-ink hover:underline" href={`/chat/${chat.id}/universe`}>
                  Turn the group into an anime or sitcom
                </Link>
              </li>
              <li>
                <Link className="text-accent-ink hover:underline" href={`/chat/${chat.id}/wrapped`}>
                  See your Chat Wrapped
                </Link>
              </li>
            </ul>
          </div>
          <div className="text-xs text-muted">
            <p className="font-medium text-ink-2">How this was read</p>
            <p className="mt-1">
              {chat.parse_report.platform === "ios" ? "iPhone" : chat.parse_report.platform === "android" ? "Android" : "Mixed"} export ·
              dates read as {chat.parse_report.date_order.split("").join("/")} · {formatNumber(chat.parse_report.system_messages)} system
              notices set aside.
            </p>
            {usage.data && usage.data.total_calls > 0 && (
              <p className="mt-2">
                AI usage so far: {usage.data.total_calls} calls · ≈ ${usage.data.total_cost_usd.toFixed(2)} at paid-tier prices.
              </p>
            )}
          </div>
        </aside>
      </section>
    </div>
  );
}
