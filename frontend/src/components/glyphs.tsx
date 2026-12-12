"use client";

/*
  Monoline drawings in a risograph style: a flat colour plate printed slightly off-register, with the
  line work on top. Each drawing illustrates one product fact or one thing a section will produce;
  none are decoration. All are aria-hidden: the text next to them carries the meaning.

  Lines use currentColor so drawings work on both the paper and the dark "screen" surface. Inside a
  <Figure>, lines draw in once when scrolled into view, then the plate slides into register
  (see the figure rules in globals.css).
*/

import { useEffect, useRef, useState, type CSSProperties, type ReactNode, type SVGProps } from "react";

import { cx } from "./ui";

const STROKE = {
  stroke: "currentColor",
  strokeWidth: 1.5,
  strokeLinecap: "round" as const,
  strokeLinejoin: "round" as const,
};

type Shape = "path" | "rect" | "circle";
type ShapeProps = Omit<SVGProps<SVGPathElement> & SVGProps<SVGRectElement> & SVGProps<SVGCircleElement>, "ref">;

/** A line that can draw itself in; `i` staggers it within its figure. */
function Ln({ as = "path", i = 0, fill, ...rest }: ShapeProps & { as?: Shape; i?: number }) {
  const El = as as "path";
  return (
    <El
      {...(rest as SVGProps<SVGPathElement>)}
      {...STROKE}
      fill={fill ?? "none"}
      pathLength={1}
      data-stroke=""
      style={{ "--i": i } as CSSProperties}
    />
  );
}

/** A flat riso colour plate, printed off-register behind the line work. */
function Plate({ as = "path", color, ...rest }: ShapeProps & { as?: Shape; color: "blue" | "red" | "yellow" }) {
  const El = as as "path";
  const fill = { blue: "var(--riso-blue)", red: "var(--accent)", yellow: "var(--riso-yellow)" }[color];
  return <El {...(rest as SVGProps<SVGPathElement>)} fill={fill} fillOpacity={color === "red" ? 0.85 : 1} data-plate="" />;
}

/** Solid ink details (dots at the ends of leader lines) that fade in after the lines. */
function Dot({ cx: x, cy: y, r = 1.8 }: { cx: number; cy: number; r?: number }) {
  return <circle cx={x} cy={y} r={r} fill="currentColor" data-ink="" />;
}

/* ───────────────────────── Feature glyphs (homepage) ───────────────────────── */

/** Evidence: a claim (quote bubble) tied by a link to the message it came from. */
export function EvidenceGlyph({ className }: { className?: string }) {
  const bubble = "M5.5 7.5h13a2 2 0 0 1 2 2v6a2 2 0 0 1-2 2h-8l-4 3.5v-3.5h-1a2 2 0 0 1-2-2v-6a2 2 0 0 1 2-2z";
  return (
    <svg viewBox="0 0 32 32" className={cx("text-ink", className)} aria-hidden>
      <Plate d={bubble} color="blue" />
      <Ln d={bubble} />
      <Ln d="M9 11.2v1.6M12 11.2v1.6" />
      <Ln d="M20.5 19.5l2.2 2.2" />
      <Ln as="rect" x="21.5" y="21.5" width="7" height="5" rx="1.5" />
      <Ln d="M23.5 24h3" />
    </svg>
  );
}

/** Any language: two speech tags, Devanagari in and Latin out. */
export function LanguageGlyph({ className }: { className?: string }) {
  const left =
    "M4 6.5h11a1.5 1.5 0 0 1 1.5 1.5v7a1.5 1.5 0 0 1-1.5 1.5H9l-3.5 3v-3H4A1.5 1.5 0 0 1 2.5 15V8A1.5 1.5 0 0 1 4 6.5z";
  return (
    <svg viewBox="0 0 32 32" className={cx("text-ink", className)} aria-hidden>
      <Plate d={left} color="red" />
      <Ln d={left} />
      <text
        x="9.5"
        y="14.6"
        textAnchor="middle"
        fontSize="8"
        fontFamily="'Kohinoor Devanagari', 'Noto Sans Devanagari', sans-serif"
        fill="currentColor"
      >
        अ
      </text>
      <Ln
        d="M17.5 13.5H28a1.5 1.5 0 0 1 1.5 1.5v7a1.5 1.5 0 0 1-1.5 1.5h-1.5v3l-3.5-3h-5.5A1.5 1.5 0 0 1 16 22v-7a1.5 1.5 0 0 1 1.5-1.5z"
        fill="var(--paper)"
      />
      <Ln d="M20.2 21.2l2.6-5.6 2.6 5.6M21.1 19.4h3.4" />
    </svg>
  );
}

/** Private: a locked wax seal with a clock tick for automatic deletion. */
export function SealGlyph({ className }: { className?: string }) {
  const scallop =
    "M16 3.5l2.3 1.8 2.9-.4 1.1 2.7 2.7 1.1-.4 2.9 1.8 2.3-1.8 2.3.4 2.9-2.7 1.1-1.1 2.7-2.9-.4L16 24.3l-2.3-1.8-2.9.4-1.1-2.7-2.7-1.1.4-2.9-1.8-2.3 1.8-2.3-.4-2.9 2.7-1.1 1.1-2.7 2.9.4z";
  return (
    <svg viewBox="0 0 32 32" className={cx("text-ink", className)} aria-hidden>
      <Plate d={scallop} color="yellow" />
      <Ln d={scallop} />
      <Ln as="rect" x="12.6" y="13" width="6.8" height="5.2" rx="1" />
      <Ln d="M14 13v-1.6a2 2 0 0 1 4 0V13" />
      <Ln as="circle" cx="25.5" cy="25.5" r="3.6" fill="var(--paper)" />
      <Ln d="M25.5 23.7v1.8l1.2.9" />
    </svg>
  );
}

/** A WhatsApp export: a document with a folded corner. */
export function ExportGlyph({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 32 32" className={cx("text-ink", className)} aria-hidden>
      <Ln d="M8 4.5h11l5.5 5.5v17a1.5 1.5 0 0 1-1.5 1.5H8A1.5 1.5 0 0 1 6.5 27V6A1.5 1.5 0 0 1 8 4.5z" />
      <Ln d="M19 4.5V10h5.5" />
      <Ln d="M10.5 15h9M10.5 18.5h7M10.5 22h9" />
    </svg>
  );
}

/** An award rosette: a medal with two ribbon tails. */
export function RosetteGlyph({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 32 32" className={cx("text-ink", className)} aria-hidden>
      <Ln d="M11.5 18.5L8.5 28l3.6-1.6 2.2 3.1 2-9.5" i={0} />
      <Ln d="M20.5 18.5l3 9.5-3.6-1.6-2.2 3.1-2-9.5" i={1} />
      <Plate as="circle" cx="16" cy="12.5" r="7.5" color="yellow" />
      <Ln as="circle" cx="16" cy="12.5" r="7.5" i={2} />
      <Ln as="circle" cx="16" cy="12.5" r="4" i={3} />
    </svg>
  );
}

/** The evidence mark: a plain message bubble, sized for inline use. */
export function EvidenceMark({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 16 16" className={className} aria-hidden>
      <path d="M2.5 3.5h11v7h-7l-3.5 3v-3h-.5z" fill="none" stroke="currentColor" strokeWidth="1.4" strokeLinejoin="round" />
    </svg>
  );
}

/** One glyph per fictional world, for the universe picker. Works on the dark screen surface. */
export function UniverseGlyph({ kind, className }: { kind: string; className?: string }) {
  const burst = Array.from({ length: 20 }, (_, k) => {
    const a = (k / 20) * Math.PI * 2 - Math.PI / 2;
    const r = k % 2 ? 6.5 : 12;
    return `${(16 + r * Math.cos(a)).toFixed(1)} ${(16 + r * Math.sin(a)).toFixed(1)}`;
  });
  const shapes: Record<string, ReactNode> = {
    anime: (
      <>
        <Plate d={`M${burst.join("L")}z`} color="red" />
        <Ln d={`M${burst.join("L")}z`} />
      </>
    ),
    superhero: (
      <>
        <Plate
          d="M4 12c3-3 8-3 12-1 4-2 9-2 12 1-.5 5-3.5 8-7 8-2.5 0-4-2-5-3.5-1 1.5-2.5 3.5-5 3.5-3.5 0-6.5-3-7-8z"
          color="blue"
        />
        <Ln d="M4 12c3-3 8-3 12-1 4-2 9-2 12 1-.5 5-3.5 8-7 8-2.5 0-4-2-5-3.5-1 1.5-2.5 3.5-5 3.5-3.5 0-6.5-3-7-8z" />
        <Ln d="M7.8 14.2c1.2-1.4 3.6-1.4 4.8 0M19.4 14.2c1.2-1.4 3.6-1.4 4.8 0" />
      </>
    ),
    sitcom: (
      <>
        <Plate d="M5 15.5a2 2 0 0 1 4 0V19h14v-3.5a2 2 0 0 1 4 0V24H5z" color="yellow" />
        <Ln d="M7 14v-3.5A2.5 2.5 0 0 1 9.5 8h13a2.5 2.5 0 0 1 2.5 2.5V14" />
        <Ln d="M5 15.5a2 2 0 0 1 4 0V19h14v-3.5a2 2 0 0 1 4 0V24H5z" />
        <Ln d="M8 24v2.5M24 24v2.5M16 19v5" />
      </>
    ),
    fantasy: (
      <>
        <Plate d="M6 23l-1.5-12 6 5L16 7l5.5 9 6-5L26 23z" color="yellow" />
        <Ln d="M6 23l-1.5-12 6 5L16 7l5.5 9 6-5L26 23z" />
        <Ln d="M6.5 26.5h19" />
      </>
    ),
    horror: (
      <>
        <Plate d="M16 4.5c2.5 3 3 5.5 0 8-3-2.5-2.5-5 0-8z" color="red" />
        <Ln d="M16 4.5c2.5 3 3 5.5 0 8-3-2.5-2.5-5 0-8z" />
        <Ln d="M16 12.5V14" />
        <Ln as="rect" x="12" y="14" width="8" height="13.5" rx="1" />
        <Ln d="M12 17.5c1.5 0 1.5 3 3 3s1-2.2 2-2.2" />
      </>
    ),
    school_drama: (
      <>
        <Plate d="M8 25l1.5-5L21 8.5a2.1 2.1 0 0 1 3 3L12.5 23z" color="blue" />
        <Ln d="M8 25l1.5-5L21 8.5a2.1 2.1 0 0 1 3 3L12.5 23z" />
        <Ln d="M19 10.5l3 3M9.5 20l3 3" />
      </>
    ),
    custom: (
      <>
        <Plate d="M16 4l7 9-7 15-7-15z" color="yellow" />
        <Ln d="M16 4l7 9-7 15-7-15z" />
        <Ln d="M16 14.5V21" />
        <Ln as="circle" cx="16" cy="13" r="1.6" />
      </>
    ),
  };
  return (
    <svg viewBox="0 0 32 32" className={className} aria-hidden>
      {shapes[kind] ?? shapes.custom}
    </svg>
  );
}

/** A small tick, for a file that is ready to read. */
export function TickGlyph({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 16 16" className={className} aria-hidden>
      <Ln d="M3 8.5l3 3 7-7" />
    </svg>
  );
}

/** A loose hand-drawn arrow showing the direction of the pipeline. */
export function PipelineArrow({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 64 24" className={className} aria-hidden>
      <Ln d="M3 14c9-5 18-6 27-3s17 3 28-2" />
      <Ln d="M51 5.5l7.5 3.5-5 6.5" />
    </svg>
  );
}

/* ───────────────────────── Figures ───────────────────────── */

/** True once the element has been at least `threshold` visible; never flips back. */
function useInView<T extends Element>(threshold = 0.35) {
  const ref = useRef<T>(null);
  const [inview, setInview] = useState(false);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const io = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting) {
          setInview(true);
          io.disconnect();
        }
      },
      { threshold },
    );
    io.observe(el);
    return () => io.disconnect();
  }, [threshold]);
  return [ref, inview] as const;
}

/**
 * Plays the draw-in for every drawing inside it (glyph lines, plates, dotted rules) once it scrolls
 * into view. Use it around a group of glyphs that should arrive together, such as a list of awards.
 */
export function DrawOnView({
  children,
  className,
  threshold = 0.2,
}: {
  children: ReactNode;
  className?: string;
  threshold?: number;
}) {
  const [ref, inview] = useInView<HTMLDivElement>(threshold);
  return (
    <div ref={ref} data-figure="" data-inview={inview ? "true" : "false"} className={className}>
      {children}
    </div>
  );
}

/**
 * A captioned figure frame (dotted grid, dashed border, vertical caption). Its drawing animates once,
 * the first time at least a third of it is on screen.
 */
export function Figure({
  caption,
  children,
  className,
  delay = 0,
  dark,
}: {
  caption: string;
  children: ReactNode;
  className?: string;
  delay?: number;
  dark?: boolean;
}) {
  const [ref, inview] = useInView<HTMLDivElement>();
  return (
    <div
      ref={ref}
      aria-hidden
      data-figure=""
      data-inview={inview ? "true" : "false"}
      style={{ "--fig-delay": `${delay}ms` } as CSSProperties}
      className={cx("fig-frame", dark ? "fig-dark text-screen-ink" : "text-ink", className)}
    >
      <span
        className={cx(
          "label-mono absolute left-1.5 top-2.5 rotate-180 [writing-mode:vertical-rl]",
          dark ? "text-screen-muted" : "text-muted",
        )}
      >
        {caption}
      </span>
      {children}
    </div>
  );
}

const FIG = "mx-auto block h-full w-full max-w-[270px]";

/** Step 1: messages tallied into bars. */
export function CountDrawing() {
  return (
    <svg viewBox="0 0 160 100" className={FIG}>
      <Plate as="rect" x="98" y="50" width="10" height="32" color="blue" />
      <Plate as="rect" x="114" y="34" width="10" height="48" color="blue" />
      <Plate as="rect" x="130" y="58" width="10" height="24" color="blue" />
      <Ln d="M18 16h32a5 5 0 0 1 5 5v4a5 5 0 0 1-5 5H22l-5 4v-4.4A5 5 0 0 1 13 25v-4a5 5 0 0 1 5-5z" i={0} />
      <Ln d="M62 40H32a5 5 0 0 0-5 5v4a5 5 0 0 0 5 5h26l5 4v-4.4a5 5 0 0 0 4-4.6v-4a5 5 0 0 0-5-5z" i={1} />
      <Ln d="M18 62h22a5 5 0 0 1 5 5v4a5 5 0 0 1-5 5H22l-5 4v-4.4A5 5 0 0 1 13 71v-4a5 5 0 0 1 5-5z" i={2} />
      <Ln d="M20 23h22M34 47h18M20 69h13" i={3} />
      <Ln d="M70 47h16M82 43l4 4-4 4" i={4} />
      <Ln d="M94 82h56" i={5} />
      <Ln as="rect" x="98" y="50" width="10" height="32" i={6} />
      <Ln as="rect" x="114" y="34" width="10" height="48" i={7} />
      <Ln as="rect" x="130" y="58" width="10" height="24" i={8} />
    </svg>
  );
}

/** Step 2: a quoted message linked to the trait it supports on a person's card. */
export function ReadDrawing() {
  const bubble = "M16 22h44a6 6 0 0 1 6 6v22a6 6 0 0 1-6 6H30l-8 8v-8h-6a6 6 0 0 1-6-6V28a6 6 0 0 1 6-6z";
  return (
    <svg viewBox="0 0 160 100" className={FIG}>
      <Plate d={bubble} color="blue" />
      <Ln d={bubble} i={0} />
      <Ln d="M20 33h36M20 40h28M20 47h32" i={1} />
      <Ln as="rect" x="96" y="14" width="54" height="72" rx="5" i={2} />
      <Ln as="circle" cx="110" cy="30" r="7" i={3} />
      <Ln d="M121 28h20M121 34h13" i={4} />
      <Ln as="rect" x="104" y="50" width="38" height="10" rx="5" i={5} />
      <Ln as="rect" x="104" y="66" width="28" height="10" rx="5" i={6} />
      <Ln d="M50 40c18 0 30 15 54 15" i={7} />
      <Dot cx={50} cy={40} />
      <Dot cx={104} cy={55} />
    </svg>
  );
}

/** Step 3: a person's card recast as frames on a film strip. */
export function RecastDrawing() {
  const holes = Array.from({ length: 6 }, (_, k) => 93 + k * 10)
    .map((x) => `M${x} 24h4v4h-4zM${x} 72h4v4h-4z`)
    .join("");
  return (
    <svg viewBox="0 0 160 100" className={FIG}>
      <Plate as="rect" x="88" y="20" width="62" height="60" rx="3" color="yellow" />
      <Ln as="rect" x="10" y="24" width="40" height="52" rx="4" i={0} />
      <Ln as="circle" cx="22" cy="37" r="5" i={1} />
      <Ln d="M31 35h13M31 40h9" i={2} />
      <Ln as="rect" x="16" y="52" width="28" height="8" rx="4" i={3} />
      <Ln d="M16 67h20" i={4} />
      <Ln d="M57 52c7-5 15-5 22 0M75 47l4.5 5-5.5 3.5" i={5} />
      <Ln as="rect" x="88" y="20" width="62" height="60" rx="3" i={6} />
      <Ln d={holes} i={7} />
      <Ln as="rect" x="92" y="33" width="26" height="34" rx="1" i={8} />
      <Ln as="rect" x="120" y="33" width="26" height="34" rx="1" i={9} />
      <Ln d="M105 41l2.3 5 5.2.6-3.9 3.5 1.1 5.2-4.7-2.7-4.7 2.7 1.1-5.2-3.9-3.5 5.2-.6z" i={10} />
      <Ln as="circle" cx="133" cy="45" r="4" i={11} />
      <Ln d="M125 61l5-6 4 4 3-3 5 5" i={12} />
    </svg>
  );
}

const PANEL = "mx-auto block h-full w-full max-w-[170px]";

/** A person's profile: a card whose traits are tied to the messages behind them. */
export function ProfileDrawing() {
  return (
    <svg viewBox="0 0 120 72" className={PANEL}>
      <Plate as="rect" x="4" y="28" width="24" height="12" rx="6" color="blue" />
      <Plate as="rect" x="93" y="44" width="23" height="12" rx="6" color="blue" />
      <Ln as="rect" x="40" y="6" width="42" height="60" rx="4" i={0} />
      <Ln as="circle" cx="52" cy="19" r="5.5" i={1} />
      <Ln d="M61 17h14M61 22h9" i={2} />
      <Ln as="rect" x="46" y="33" width="30" height="8" rx="4" i={3} />
      <Ln as="rect" x="46" y="47" width="22" height="8" rx="4" i={4} />
      <Ln as="rect" x="4" y="28" width="24" height="12" rx="6" i={5} />
      <Ln as="rect" x="93" y="44" width="23" height="12" rx="6" i={6} />
      <Ln d="M28 34c7 0 11 3 18 3M93 50c-9 0-14 1-25 1" i={7} />
      <Dot cx={28} cy={34} r={1.5} />
      <Dot cx={93} cy={50} r={1.5} />
    </svg>
  );
}

/** The group: people as nodes, conversations as the lines between them. */
export function GroupDrawing() {
  const nodes: [number, number, number][] = [
    [22, 40, 7],
    [50, 17, 6],
    [58, 50, 9],
    [90, 26, 6],
    [100, 56, 5],
  ];
  return (
    <svg viewBox="0 0 120 72" className={PANEL}>
      <Ln d="M22 40L50 17M22 40L58 50M50 17L58 50M50 17L90 26M58 50L90 26M58 50L100 56M90 26L100 56" i={0} />
      <Plate as="circle" cx="58" cy="50" r="9" color="blue" />
      {nodes.map(([x, y, r], k) => (
        <Ln key={k} as="circle" cx={x} cy={y} r={r} fill={k === 2 ? "none" : "var(--paper)"} i={k + 1} />
      ))}
    </svg>
  );
}

/** A pair: two people and the exchanges that pass between them. */
export function PairDrawing() {
  return (
    <svg viewBox="0 0 120 72" className={PANEL}>
      <Plate as="circle" cx="28" cy="36" r="9" color="blue" />
      <Plate as="circle" cx="92" cy="36" r="9" color="red" />
      <Ln as="circle" cx="28" cy="36" r="9" i={0} />
      <Ln as="circle" cx="92" cy="36" r="9" i={1} />
      <Ln d="M38 29c13-11 31-11 44 0M77 24.5l5 4.5-6.5 1.5" i={2} />
      <Ln d="M82 43c-13 11-31 11-44 0M43 47.5l-5-4.5 6.5-1.5" i={3} />
    </svg>
  );
}

/** The universe: a clapperboard, ready to start the season. */
export function ClapperDrawing() {
  return (
    <svg viewBox="0 0 120 72" className={PANEL}>
      <Plate as="rect" x="34" y="30" width="52" height="34" rx="2" color="yellow" />
      <Ln as="rect" x="34" y="30" width="52" height="34" rx="2" i={0} />
      <Ln d="M34 26.5l50-10 1.6 8-50 10z" i={1} />
      <Ln d="M45 24.3l5-7.3M57 21.9l5-7.3M69 19.5l5-7.3" i={2} />
      <Ln d="M40 42h40M40 49h26M40 56h33" i={3} />
    </svg>
  );
}

/** Wrapped: the year's chat, tied up as a parcel with a gift tag. */
export function ParcelDrawing() {
  return (
    <svg viewBox="0 0 120 72" className={PANEL}>
      <Plate as="rect" x="30" y="26" width="52" height="40" rx="3" color="red" />
      <Ln as="rect" x="30" y="26" width="52" height="40" rx="3" i={0} />
      <Ln d="M56 26v40M30 42h52" i={1} />
      <Ln d="M56 26c-9-12-21-6-13 0zM56 26c9-12 21-6 13 0z" i={2} />
      <Ln d="M66 21c8-4 15-7 24-8" i={3} />
      <Ln d="M90 9l14-1.5 1.2 11-14 1.5-3-4.5z" i={4} />
      <Ln d="M95 13.5h6" i={5} />
    </svg>
  );
}

/** Lore: an open ledger with a bookmark, the group's archive. */
export function LedgerDrawing() {
  const left = "M60 18c-12-6-30-6-42-2v44c12-4 30-4 42 2z";
  return (
    <svg viewBox="0 0 120 72" className={PANEL}>
      <Plate d={left} color="yellow" />
      <Ln d={left} i={0} />
      <Ln d="M60 18c12-6 30-6 42-2v44c-12-4-30-4-42 2z" i={1} />
      <Ln d="M26 27c8-1.5 18-1.5 26 0M26 34c8-1.5 18-1.5 26 0M26 41c6-1 14-1 20 0" i={2} />
      <Ln d="M68 27c8-1.5 18-1.5 26 0M68 34c6-1 14-1 20 0M68 41c8-1.5 18-1.5 26 0" i={3} />
      <Ln d="M86 14v26l4-4 4 4V15" i={4} />
    </svg>
  );
}

/** Ask: a question searched against the messages that answer it. */
export function AskDrawing() {
  return (
    <svg viewBox="0 0 120 72" className={PANEL}>
      <Plate as="circle" cx="80" cy="34" r="13" color="blue" />
      <Ln
        d="M17 8h30a4.5 4.5 0 0 1 4.5 4.5v3a4.5 4.5 0 0 1-4.5 4.5H21l-4.5 3.5v-3.6A4.5 4.5 0 0 1 12.5 15.5v-3A4.5 4.5 0 0 1 17 8z"
        i={0}
      />
      <Ln
        d="M60 28H28a4.5 4.5 0 0 0-4.5 4.5v3A4.5 4.5 0 0 0 28 40h28l4.5 3.5v-3.6a4.5 4.5 0 0 0 4-4.4v-3A4.5 4.5 0 0 0 60 28z"
        i={1}
      />
      <Ln
        d="M17 48h22a4.5 4.5 0 0 1 4.5 4.5v3A4.5 4.5 0 0 1 39 60H21l-4.5 3.5v-3.6A4.5 4.5 0 0 1 12.5 55.5v-3A4.5 4.5 0 0 1 17 48z"
        i={2}
      />
      <Ln d="M19 14h20M30 34h16M19 54h14" i={2} />
      <Ln as="circle" cx="80" cy="34" r="13" i={3} />
      <Ln d="M89.5 43.5l12 12" i={4} />
      <Ln d="M76.5 30.5a3.6 3.6 0 1 1 5 3.3c-1 .5-1.5 1.2-1.5 2.4" i={5} />
      <Dot cx={80} cy={39.5} r={1.1} />
    </svg>
  );
}
