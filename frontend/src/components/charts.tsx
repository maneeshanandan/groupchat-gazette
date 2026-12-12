"use client";

// Small, dependency-free SVG/HTML charts. Single series → one hue, no legend; sequential heatmap → one-hue ramp.
// Every chart has a hover/focus tooltip and a "table" view for accessibility.

import { useState, type ReactNode } from "react";

import { cx, formatNumber, count } from "./ui";

const SEQ = ["var(--seq-0)", "var(--seq-1)", "var(--seq-2)", "var(--seq-3)", "var(--seq-4)", "var(--seq-5)", "var(--seq-6)"];

function ChartFrame({
  title,
  subtitle,
  table,
  children,
}: {
  title: string;
  subtitle?: string;
  table: { head: string[]; rows: (string | number)[][] };
  children: ReactNode;
}) {
  const [asTable, setAsTable] = useState(false);
  return (
    <figure className="min-w-0">
      <div className="mb-3 flex items-baseline justify-between gap-3">
        <figcaption>
          <span className="text-[17px] font-semibold">{title}</span>
          {subtitle && <span className="block text-xs text-muted">{subtitle}</span>}
        </figcaption>
        <button className="shrink-0 font-mono text-[11.5px] text-muted hover:text-ink hover:underline" onClick={() => setAsTable((t) => !t)}>
          {asTable ? "Show chart" : "Show table"}
        </button>
      </div>
      {asTable ? (
        <div className="max-h-72 overflow-auto rounded-lg border border-line">
          <table className="w-full text-sm">
            <thead className="label-mono sticky top-0 bg-paper-2 text-left text-muted">
              <tr>
                {table.head.map((h) => (
                  <th key={h} className="px-3 py-1.5 font-medium">
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="tabular">
              {table.rows.map((r, i) => (
                <tr key={i} className="border-t border-line">
                  {r.map((c, j) => (
                    <td key={j} className="px-3 py-1.5">
                      {typeof c === "number" ? formatNumber(c) : c}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        children
      )}
    </figure>
  );
}

export type ColumnDatum = { label: string; value: number; tick?: string };

export function ColumnChart({
  title,
  subtitle,
  data,
  height = 160,
  unit = "messages",
}: {
  title: string;
  subtitle?: string;
  data: ColumnDatum[];
  height?: number;
  unit?: string;
}) {
  const [hover, setHover] = useState<number | null>(null);
  const max = Math.max(1, ...data.map((d) => d.value));
  const ticks = [0, 0.5, 1].map((f) => Math.round(max * f));
  return (
    <ChartFrame title={title} subtitle={subtitle} table={{ head: ["", unit], rows: data.map((d) => [d.label, d.value]) }}>
      <div className="relative" style={{ height: height + 22 }}>
        {/* recessive grid */}
        {ticks.map((t) => (
          <div key={t} className="absolute left-8 right-0 border-t border-line/70" style={{ bottom: 22 + (t / max) * height }}>
            <span className="tabular absolute -left-8 -top-2 w-7 text-right font-mono text-[10px] text-muted">{t >= 1000 ? `${Math.round(t / 100) / 10}k` : t}</span>
          </div>
        ))}
        <div className="absolute bottom-[22px] left-8 right-0 flex items-end gap-[2px]" style={{ height }} onMouseLeave={() => setHover(null)}>
          {data.map((d, i) => (
            <button
              key={i}
              type="button"
              className="group relative flex h-full flex-1 items-end justify-center focus:outline-none"
              onMouseEnter={() => setHover(i)}
              onFocus={() => setHover(i)}
              onBlur={() => setHover(null)}
              aria-label={`${d.label}: ${formatNumber(d.value)} ${unit}`}
            >
              <span
                className={cx("block w-full max-w-6 rounded-t-[4px] transition-colors", hover === i ? "bg-accent-ink" : "bg-accent")}
                style={{ height: d.value > 0 ? Math.max(2, (d.value / max) * height) : 0 }}
              />
            </button>
          ))}
        </div>
        <div className="absolute bottom-0 left-8 right-0 flex gap-[2px] font-mono text-[10px] text-muted">
          {data.map((d, i) => (
            <span key={i} className="flex min-w-0 flex-1 justify-center overflow-visible whitespace-nowrap">
              {d.tick ?? ""}
            </span>
          ))}
        </div>
        {hover !== null && data[hover] && (
          <div
            className="pointer-events-none absolute z-10 -translate-x-1/2 rounded-md bg-ink px-2.5 py-1.5 text-xs text-paper shadow"
            style={{ left: `calc(2rem + (100% - 2rem) * ${(hover + 0.5) / data.length})`, bottom: height + 26 }}
          >
            <span className="block text-paper/70">{data[hover].label}</span>
            <span className="tabular font-medium">
              {formatNumber(data[hover].value)} {unit}
            </span>
          </div>
        )}
      </div>
    </ChartFrame>
  );
}

const DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];

export function Heatmap({ title, subtitle, grid }: { title: string; subtitle?: string; grid: number[][] }) {
  const [hover, setHover] = useState<[number, number] | null>(null);
  const max = Math.max(1, ...grid.flat());
  const step = (v: number) => (v === 0 ? 0 : Math.min(SEQ.length - 1, 1 + Math.floor((v / max) * (SEQ.length - 1.001))));
  return (
    <ChartFrame
      title={title}
      subtitle={subtitle}
      table={{ head: ["Day", ...Array.from({ length: 24 }, (_, h) => `${h}h`)], rows: grid.map((r, d) => [DAYS[d], ...r]) }}
    >
      <div className="relative overflow-x-auto" onMouseLeave={() => setHover(null)}>
        <div className="grid min-w-[520px] gap-[2px]" style={{ gridTemplateColumns: "34px repeat(24, minmax(0, 1fr))" }}>
          {grid.map((row, d) => (
            <div key={d} className="contents">
              <span className="pr-1 text-right font-mono text-[10px] leading-[18px] text-muted">{DAYS[d]}</span>
              {row.map((v, h) => (
                <button
                  key={h}
                  type="button"
                  aria-label={`${DAYS[d]} ${h}:00 — ${count(v, "message")}`}
                  onMouseEnter={() => setHover([d, h])}
                  onFocus={() => setHover([d, h])}
                  className={cx("h-[18px] rounded-[3px]", hover && hover[0] === d && hover[1] === h && "ring-2 ring-ink")}
                  style={{ background: SEQ[step(v)] }}
                />
              ))}
            </div>
          ))}
          <span />
          {Array.from({ length: 24 }, (_, h) => (
            <span key={h} className="text-center font-mono text-[10px] text-muted">
              {h % 6 === 0 ? `${h}h` : ""}
            </span>
          ))}
        </div>
        <div className="mt-3 flex items-center justify-between gap-4 text-xs text-muted">
          <span className="tabular" aria-live="polite">
            {hover ? `${DAYS[hover[0]]} ${String(hover[1]).padStart(2, "0")}:00 — ${count(grid[hover[0]][hover[1]], "message")}` : "Hover a cell for details"}
          </span>
          <span className="flex items-center gap-1.5">
            fewer
            {SEQ.map((c) => (
              <span key={c} className="h-2.5 w-3 rounded-[2px]" style={{ background: c }} />
            ))}
            more
          </span>
        </div>
      </div>
    </ChartFrame>
  );
}

export function BarList({
  title,
  subtitle,
  items,
  unit = "messages",
}: {
  title: string;
  subtitle?: string;
  items: { label: ReactNode; text: string; value: number; note?: string }[];
  unit?: string;
}) {
  const max = Math.max(1, ...items.map((i) => i.value));
  return (
    <ChartFrame title={title} subtitle={subtitle} table={{ head: ["", unit], rows: items.map((i) => [i.text, i.value]) }}>
      <ul className="space-y-2.5">
        {items.map((it, i) => (
          <li key={i} className="grid grid-cols-[minmax(0,9rem)_1fr_auto] items-center gap-3 text-sm" title={`${it.text}: ${formatNumber(it.value)} ${unit}`}>
            <span className="truncate">{it.label}</span>
            <span className="h-3 rounded-r-[4px] bg-accent" style={{ width: `${Math.max(1, (it.value / max) * 100)}%` }} />
            <span className="tabular text-right text-ink-2">
              {formatNumber(it.value)}
              {it.note && <span className="ml-1 text-xs text-muted">{it.note}</span>}
            </span>
          </li>
        ))}
      </ul>
    </ChartFrame>
  );
}
