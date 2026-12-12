"use client";

import type { ButtonHTMLAttributes, ReactNode, Ref } from "react";

export function cx(...parts: (string | false | null | undefined)[]) {
  return parts.filter(Boolean).join(" ");
}

type ButtonProps = ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: "primary" | "secondary" | "ghost" | "danger" | "screen";
  size?: "sm" | "md";
  loading?: boolean;
  ref?: Ref<HTMLButtonElement>;
};

export function Button({ variant = "primary", size = "md", loading, className, children, disabled, ...rest }: ButtonProps) {
  const base =
    "inline-flex items-center justify-center gap-2 rounded-full font-medium transition-colors disabled:cursor-not-allowed disabled:opacity-50";
  const sizes = { sm: "h-8 px-3.5 text-sm", md: "h-10 px-5 text-[15px]" };
  const variants = {
    primary: "bg-ink text-paper hover:bg-ink-2",
    secondary: "border border-ink/20 bg-transparent text-ink hover:border-ink/50",
    ghost: "text-ink-2 hover:bg-paper-2 hover:text-ink",
    danger: "border border-bad/30 text-bad hover:bg-bad/5",
    screen: "bg-screen-ink text-screen hover:bg-white",
  };
  return (
    <button
      className={cx(base, sizes[size], variants[variant], className)}
      disabled={disabled || loading}
      aria-busy={loading || undefined}
      {...rest}
    >
      {loading && <Spinner />}
      {children}
    </button>
  );
}

export function Spinner({ className }: { className?: string }) {
  return (
    <span
      aria-hidden
      className={cx("inline-block h-3.5 w-3.5 animate-spin rounded-full border-2 border-current border-r-transparent", className)}
    />
  );
}

export function Eyebrow({ children, className }: { children: ReactNode; className?: string }) {
  return <p className={cx("text-xs font-medium uppercase tracking-[0.14em] text-muted", className)}>{children}</p>;
}

export function SectionTitle({ eyebrow, title, children }: { eyebrow?: string; title: string; children?: ReactNode }) {
  return (
    <div className="mb-5 flex flex-wrap items-end justify-between gap-3">
      <div>
        {eyebrow && <Eyebrow className="mb-1">{eyebrow}</Eyebrow>}
        <h2 className="font-display text-3xl leading-tight">{title}</h2>
      </div>
      {children}
    </div>
  );
}

const KIND_STYLES = {
  observed: { label: "Observed", title: "Evidence-backed: every point cites real messages", cls: "bg-good/10 text-good" },
  interpretation: { label: "Interpretation", title: "AI interpretation of the observed patterns", cls: "bg-ink/5 text-ink-2" },
  fiction: { label: "Fiction", title: "Explicitly fictional entertainment — not a claim about real events", cls: "bg-accent-soft text-accent-ink" },
  measured: { label: "Measured", title: "Calculated directly from your messages", cls: "bg-ink text-paper" },
} as const;

export function KindTag({ kind }: { kind: keyof typeof KIND_STYLES }) {
  const k = KIND_STYLES[kind];
  return (
    <span title={k.title} className={cx("inline-flex h-5 items-center rounded-full px-2 text-[11px] font-medium", k.cls)}>
      {k.label}
    </span>
  );
}

export function Notice({ tone = "info", title, children }: { tone?: "info" | "warn" | "error"; title?: string; children: ReactNode }) {
  const styles = {
    info: "border-line bg-card",
    warn: "border-warn/30 bg-[#fbf3e2]",
    error: "border-bad/30 bg-[#fbeae7]",
  };
  return (
    <div role={tone === "error" ? "alert" : "status"} className={cx("rounded-lg border px-4 py-3 text-sm", styles[tone])}>
      {title && <p className="mb-0.5 font-medium">{title}</p>}
      <div className="text-ink-2">{children}</div>
    </div>
  );
}

export function EmptyState({ title, children, action }: { title: string; children?: ReactNode; action?: ReactNode }) {
  return (
    <div className="rounded-xl border border-dashed border-line px-6 py-10 text-center">
      <p className="font-display text-2xl">{title}</p>
      {children && <div className="mx-auto mt-2 max-w-md text-sm text-ink-2">{children}</div>}
      {action && <div className="mt-5 flex justify-center">{action}</div>}
    </div>
  );
}

export function Skeleton({ lines = 3, className }: { lines?: number; className?: string }) {
  return (
    <div className={cx("animate-pulse space-y-3", className)} aria-label="Loading" role="status">
      {Array.from({ length: lines }).map((_, i) => (
        <div key={i} className="h-4 rounded bg-paper-2" style={{ width: `${92 - i * 13}%` }} />
      ))}
    </div>
  );
}

export function Segmented<T extends string>({
  value,
  options,
  onChange,
  label,
  disabled,
}: {
  value: T;
  options: { value: T; label: string }[];
  onChange: (v: T) => void;
  label: string;
  disabled?: boolean;
}) {
  return (
    <div role="radiogroup" aria-label={label} className="inline-flex flex-wrap rounded-full border border-line bg-card p-0.5">
      {options.map((o) => (
        <button
          key={o.value}
          role="radio"
          aria-checked={value === o.value}
          disabled={disabled}
          onClick={() => onChange(o.value)}
          className={cx(
            "h-8 rounded-full px-3 text-sm transition-colors disabled:opacity-50",
            value === o.value ? "bg-ink text-paper" : "text-ink-2 hover:text-ink",
          )}
        >
          {o.label}
        </button>
      ))}
    </div>
  );
}

export function Field({ label, children, hint }: { label: string; children: ReactNode; hint?: string }) {
  return (
    <label className="block">
      <span className="mb-1.5 block text-xs font-medium uppercase tracking-wider text-muted">{label}</span>
      {children}
      {hint && <span className="mt-1 block text-xs text-muted">{hint}</span>}
    </label>
  );
}

export function Select<T extends string>({
  value,
  onChange,
  options,
  ariaLabel,
  className,
}: {
  value: T;
  onChange: (v: T) => void;
  options: { value: T; label: string }[];
  ariaLabel?: string;
  className?: string;
}) {
  return (
    <select
      aria-label={ariaLabel}
      value={value}
      onChange={(e) => onChange(e.target.value as T)}
      className={cx("h-9 rounded-lg border border-line bg-card px-3 text-sm text-ink", className)}
    >
      {options.map((o) => (
        <option key={o.value} value={o.value}>
          {o.label}
        </option>
      ))}
    </select>
  );
}

export function formatDate(iso: string | null | undefined, opts: Intl.DateTimeFormatOptions = { day: "numeric", month: "short", year: "numeric" }) {
  if (!iso) return "—";
  const d = new Date(iso.length === 10 ? `${iso}T00:00:00` : iso);
  return Number.isNaN(d.getTime()) ? iso : d.toLocaleDateString("en-GB", opts);
}

export function formatNumber(n: number) {
  return n.toLocaleString("en-GB");
}

/** "1 message", "3 messages" — numbers formatted, nouns agreeing. */
export function count(n: number, singular: string, plural = `${singular}s`) {
  return `${formatNumber(n)} ${n === 1 ? singular : plural}`;
}

export function hourLabel(h: number) {
  const suffix = h < 12 ? "am" : "pm";
  const hh = h % 12 === 0 ? 12 : h % 12;
  return `${hh}${suffix}`;
}
