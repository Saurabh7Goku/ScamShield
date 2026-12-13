"use client";

import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { useElapsed } from "@/lib/motion";
import type { Indicator, Report } from "@/lib/types";

export type Pending = { text?: string; imageUrl?: string; kind: "text" | "pdf" | "image" | "url"; startedAt: number };

type Segment = { key: string; text: string; mark?: Indicator };

/** Split the offer into plain and highlighted pieces. Overlapping spans keep the first (most severe) one.
 *  Keys are character offsets, so marks that survive from the rules preview keep their DOM node (and don't re-animate). */
function segments(text: string, indicators: Indicator[]): Segment[] {
  const spans = indicators
    .filter((i) => i.start !== null && i.end !== null && i.end! > i.start!)
    .sort((a, b) => a.start! - b.start!);
  const out: Segment[] = [];
  let cursor = 0;
  for (const s of spans) {
    if (s.start! < cursor) continue;
    if (s.start! > cursor) out.push({ key: `t${cursor}`, text: text.slice(cursor, s.start!) });
    out.push({ key: `m${s.start}-${s.end}`, text: text.slice(s.start!, s.end!), mark: s });
    cursor = s.end!;
  }
  if (cursor < text.length) out.push({ key: `t${cursor}`, text: text.slice(cursor) });
  return out;
}

const STAMP = {
  high: { word: "LIKELY SCAM", color: "var(--color-stamp)" },
  medium: { word: "VERIFY FIRST", color: "var(--color-caution)" },
  low: { word: "LOOKS GENUINE", color: "var(--color-safe)" },
} as const;

const SEVERITY = { critical: "Critical", high: "High", medium: "Medium", low: "Low" } as const;
const SOURCE_LABEL: Record<string, string> = {
  text: "Pasted offer",
  pdf: "Offer letter (PDF)",
  image: "Text read from your screenshot",
  url: "Text from the website",
};

/** The live inspection log shown while the check runs: real steps, ticked off as they actually finish. */
function InspectionLog({ pending, preview }: { pending: Pending; preview: Report | null }) {
  const elapsed = useElapsed(pending.startedAt, true);
  const steps: { label: string; done: boolean }[] =
    pending.kind === "image"
      ? [
          { label: "Reading the text in your image", done: false },
          { label: "Checking red-flag rules and company domains", done: false },
          { label: "On-device AI reviewing the offer", done: false },
        ]
      : [
          { label: "Reading the offer", done: true },
          {
            label: preview
              ? `Rules found ${preview.indicators.length} red flag${preview.indicators.length === 1 ? "" : "s"}`
              : "Checking red-flag rules and company domains",
            done: preview !== null,
          },
          { label: "On-device AI reading it like a recruiter would", done: false },
        ];
  const current = steps.findIndex((s) => !s.done);
  return (
    <div className="log rounded-md bg-ink px-4 py-3 text-paper" role="status" aria-live="polite">
      <div className="flex items-center justify-between gap-4 text-xs text-paper/70">
        <span>Inspection in progress</span>
        <span className="font-letter tabular-nums">{elapsed.toFixed(1)} s</span>
      </div>
      <ol className="mt-2 space-y-1 text-sm">
        {steps.map((s, i) => (
          <li key={i} className={`flex items-center gap-2 ${i > current && current !== -1 ? "text-paper/45" : ""}`}>
            <span aria-hidden className="grid w-4 place-items-center">
              {s.done ? (
                <span className="text-[#7ee2b0]">✓</span>
              ) : i === current ? (
                <span className="spinner" />
              ) : (
                <span className="h-1.5 w-1.5 rounded-full bg-paper/40" />
              )}
            </span>
            {s.label}
          </li>
        ))}
      </ol>
    </div>
  );
}

/** Evidence card that pops out of a highlight. */
function FlagPopover({ flag, n, pos, onClose }: { flag: Indicator; n: number; pos: { top: number; left: number; arrow: number }; onClose: () => void }) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => ref.current?.focus(), [flag.id]);
  return (
    <div
      ref={ref}
      role="dialog"
      aria-label={flag.title}
      tabIndex={-1}
      className="popover absolute z-30 w-[min(20rem,calc(100%-2rem))] rounded-lg bg-ink p-4 text-paper shadow-[0_20px_40px_-12px_rgba(29,36,51,0.6)] outline-none"
      style={{ top: pos.top, left: pos.left }}
      onKeyDown={(e) => e.key === "Escape" && onClose()}
    >
      <span aria-hidden className="absolute -top-1.5 h-3 w-3 rotate-45 bg-ink" style={{ left: pos.arrow }} />
      <div className="flex items-center justify-between gap-3">
        <span className={`pin pin-${flag.severity}`}>{n}</span>
        <span className="text-xs text-paper/70">
          {SEVERITY[flag.severity]} · {flag.source === "rule" ? "red-flag rule" : "AI model"}
        </span>
        <button type="button" onClick={onClose} className="ml-auto rounded px-1.5 text-paper/70 hover:text-paper" aria-label="Close">
          ✕
        </button>
      </div>
      <p className="mt-2 font-bold leading-snug">{flag.title}</p>
      <p className="mt-1.5 text-sm leading-relaxed text-paper/85">{flag.explanation}</p>
    </div>
  );
}

export function OfferSheet({
  report,
  preview,
  pending,
  active,
  onActivate,
}: {
  report: Report | null;
  preview: Report | null;
  pending: Pending | null;
  active: string | null;
  onActivate: (id: string | null) => void;
}) {
  const sheet = useRef<HTMLDivElement>(null);
  const shown = report ?? preview;
  const text = shown?.text ?? pending?.text ?? "";
  const scanning = pending !== null && report === null;
  const flags = shown?.indicators ?? [];
  const numberOf = new Map(flags.map((f, i) => [f.id, i + 1]));
  const activeFlag = flags.find((f) => f.id === active) ?? null;
  const [pos, setPos] = useState<{ top: number; left: number; arrow: number } | null>(null);

  // Place the popover under the active highlight, clamped inside the sheet.
  useLayoutEffect(() => {
    if (!activeFlag || !sheet.current) return setPos(null);
    const el = sheet.current.querySelector<HTMLElement>(`[data-flag="${CSS.escape(activeFlag.id)}"]`);
    if (!el) return setPos(null);
    const s = sheet.current.getBoundingClientRect();
    const rects = el.getClientRects();
    const r = rects[rects.length - 1] ?? el.getBoundingClientRect(); // a wrapped highlight: open under its last line
    const width = Math.min(320, s.width - 32);
    const left = Math.max(16, Math.min(r.left - s.left, s.width - width - 16));
    setPos({ top: r.bottom - s.top + 10, left, arrow: Math.max(12, Math.min(r.left - s.left - left + 12, width - 24)) });
  }, [activeFlag, shown]);

  // Close on outside click.
  useEffect(() => {
    if (!active) return;
    const close = (e: PointerEvent) => {
      const t = e.target as HTMLElement;
      if (!t.closest(".popover") && !t.closest("[data-flag]") && !t.closest("[data-flag-link]")) onActivate(null);
    };
    document.addEventListener("pointerdown", close);
    return () => document.removeEventListener("pointerdown", close);
  }, [active, onActivate]);

  let markIndex = 0;
  return (
    <div>
      <div
        ref={sheet}
        data-stamped={report ? "true" : "false"}
        className="sheet relative z-10 min-h-[28rem] rounded-sm bg-paper px-7 py-8 shadow-[0_18px_40px_-18px_rgba(29,36,51,0.45)] sm:px-10"
      >
        {!shown && !pending && (
          <div className="flex min-h-[24rem] flex-col justify-center text-ink-soft">
            <p className="font-letter text-lg leading-relaxed">
              Your offer will appear here. Every suspicious line gets marked like a highlighter on paper, and the verdict is stamped at the top.
            </p>
            <p className="mt-4 text-sm">Click any highlight to see why it was flagged.</p>
          </div>
        )}

        {scanning && (
          <div aria-hidden className="pointer-events-none absolute inset-0 z-20 overflow-hidden rounded-sm">
            <div className="scanner" />
          </div>
        )}

        {(pending || shown) && (
          <>
            {report && (
              <div className="stamp-wrap pointer-events-none absolute right-5 top-6 z-10 sm:right-8" aria-hidden="true">
                <div
                  className="stamp select-none rounded-md border-[5px] px-4 py-2 text-center"
                  style={{ borderColor: STAMP[report.level].color, color: STAMP[report.level].color }}
                >
                  <div className="display text-2xl leading-none sm:text-3xl">{STAMP[report.level].word}</div>
                  <div className="mt-1 font-letter text-sm font-bold">risk {report.score}/100</div>
                </div>
              </div>
            )}

            {/* While scanning the log can use the width; once stamped, leave the stamp its corner
                (on phones the stamp spans the sheet, so the caption drops below it). */}
            <div className={scanning ? "mb-5 sm:max-w-[62%]" : "mb-5 pt-24 sm:min-h-20 sm:max-w-[52%] sm:pt-0"}>
              {scanning ? (
                <InspectionLog pending={pending!} preview={preview} />
              ) : (
                <p className="text-sm text-ink-soft">
                  {SOURCE_LABEL[shown!.input_type]}
                  {shown!.truncated && ", first 20,000 characters analysed"}
                  {flags.some((f) => f.start !== null) && (
                    <>
                      <br />
                      <span className="text-ink">Click a highlight to see why.</span>
                    </>
                  )}
                </p>
              )}
            </div>

            {!text && pending?.imageUrl && (
              // eslint-disable-next-line @next/next/no-img-element
              <img src={pending.imageUrl} alt="Your uploaded offer" className="mx-auto max-h-[34rem] rounded border border-desk object-contain" />
            )}

            <div className="whitespace-pre-wrap break-words font-letter text-[15px] leading-[1.95] sm:text-base">
              {segments(text, flags).map((seg) => {
                if (!seg.mark) return <span key={seg.key}>{seg.text}</span>;
                const m = seg.mark;
                const delay = markIndex++ * 140;
                return (
                  <mark
                    key={seg.key}
                    data-flag={m.id}
                    tabIndex={0}
                    role="button"
                    aria-label={`Red flag ${numberOf.get(m.id)}: ${m.title}`}
                    aria-expanded={active === m.id}
                    onClick={() => onActivate(active === m.id ? null : m.id)}
                    onKeyDown={(e) => {
                      if (e.key === "Enter" || e.key === " ") {
                        e.preventDefault();
                        onActivate(active === m.id ? null : m.id);
                      }
                    }}
                    className={`mark-${m.severity} draw text-ink ${active === m.id ? "is-active" : ""}`}
                    style={{ "--d": `${delay}ms` } as React.CSSProperties}
                  >
                    {seg.text}
                    <sup className={`pin pin-${m.severity} pin-pop ml-0.5`} style={{ "--d": `${delay + 380}ms` } as React.CSSProperties} aria-hidden>
                      {numberOf.get(m.id)}
                    </sup>
                  </mark>
                );
              })}
            </div>
          </>
        )}

        {activeFlag && pos && (
          <FlagPopover flag={activeFlag} n={numberOf.get(activeFlag.id)!} pos={pos} onClose={() => onActivate(null)} />
        )}
      </div>

      {report?.scam_type && (
        <div className="slip-wrap -mt-1 overflow-hidden px-3 pb-4">
          <aside className="slip rounded-b-md px-6 pb-4 pt-5 font-letter" aria-label="The scammer's likely next move">
            <p className="font-sans text-sm font-bold">Their likely next move</p>
            <p className="mt-1 leading-relaxed">{report.scam_type.next_move}</p>
          </aside>
        </div>
      )}
    </div>
  );
}
