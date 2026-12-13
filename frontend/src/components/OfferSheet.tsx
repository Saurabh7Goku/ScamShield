"use client";

import { useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";
import { useElapsed } from "@/lib/motion";
import type { Indicator, Report } from "@/lib/types";

export type Pending = { text?: string; imageUrl?: string; kind: "text" | "pdf" | "image" | "url"; startedAt: number };

type Segment = { key: string; text: string; mark?: Indicator };
type PopoverPos = { top: number; left: number; arrow: number; flip: boolean };
const MIN_FONT = 11.5; // px: the smallest the letter shrinks to when fitting it on screen

/** Split the offer into plain and highlighted pieces. Overlapping spans keep the first (most severe) one.
 *  Keys are character offsets, so marks that survive from the rules preview keep their DOM node (and don't re-animate). */
/** The API counts characters the way Python does (one per code point), JavaScript strings count UTF-16 units,
 *  so an emoji (two units) shifts every highlight after it. Map code-point offsets to string indexes. */
function utf16Index(text: string): (cp: number) => number {
  const map: number[] = [];
  for (let i = 0; i < text.length; i++) {
    map.push(i);
    const c = text.charCodeAt(i);
    if (c >= 0xd800 && c <= 0xdbff && i + 1 < text.length) i++; // high surrogate: skip its pair
  }
  map.push(text.length);
  return (cp) => map[Math.min(cp, map.length - 1)];
}

function segments(text: string, indicators: Indicator[]): Segment[] {
  const at = utf16Index(text);
  const spans = indicators
    .filter((i) => i.start !== null && i.end !== null && i.end! > i.start!)
    .map((i) => ({ ind: i, start: at(i.start!), end: at(i.end!) }))
    .sort((a, b) => a.start - b.start);
  const out: Segment[] = [];
  let cursor = 0;
  for (const s of spans) {
    if (s.start < cursor) continue;
    if (s.start > cursor) out.push({ key: `t${cursor}`, text: text.slice(cursor, s.start) });
    out.push({ key: `m${s.start}-${s.end}`, text: text.slice(s.start, s.end), mark: s.ind });
    cursor = s.end;
  }
  if (cursor < text.length) out.push({ key: `t${cursor}`, text: text.slice(cursor) });
  return out;
}

/** Blank lines between paragraphs become a half-line gap instead of a full empty line, so letters stay compact. */
function compactParagraphs(text: string): React.ReactNode {
  const parts = text.split(/\r?\n[ \t]*(?:\r?\n[ \t]*)+/);
  if (parts.length === 1) return text;
  return parts.map((part, i) => (
    <span key={i}>
      {i > 0 && <span aria-hidden className="block h-[0.55em]" />}
      {part}
    </span>
  ));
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
function FlagPopover({ flag, n, pos, onClose }: { flag: Indicator; n: number; pos: PopoverPos; onClose: () => void }) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => ref.current?.focus(), [flag.id]);
  return (
    <div
      ref={ref}
      role="dialog"
      aria-label={flag.title}
      tabIndex={-1}
      className="popover absolute z-30 w-[min(20rem,calc(100%-2rem))] rounded-lg bg-ink p-4 text-paper shadow-[0_20px_40px_-12px_rgba(29,36,51,0.6)] outline-none"
      style={{ top: pos.top, left: pos.left, transform: pos.flip ? "translateY(-100%)" : undefined }}
      onKeyDown={(e) => e.key === "Escape" && onClose()}
    >
      <span aria-hidden className={`absolute h-3 w-3 rotate-45 bg-ink ${pos.flip ? "-bottom-1.5" : "-top-1.5"}`} style={{ left: pos.arrow }} />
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
  const textBox = useRef<HTMLDivElement>(null);
  const [pos, setPos] = useState<PopoverPos | null>(null);

  // Fit the whole letter on screen: pick the largest font size (between MIN_FONT and the normal size) at which
  // the full sheet fits the window height. Only very long letters go below that floor and let the page grow.
  const fit = useCallback(() => {
    const box = textBox.current;
    const el = sheet.current;
    if (!box || !el) return;
    const max = window.innerWidth >= 640 ? 15 : 14;
    // Desktop: the sheet sits beside the input, below the header, so fit it from where it starts on the page.
    // Phones scroll the sheet to the top of the screen when a check starts, so it gets the whole height.
    const startsAt = el.getBoundingClientRect().top + window.scrollY;
    const room =
      window.innerWidth >= 1024
        ? Math.max(window.innerHeight - startsAt - 24, window.innerHeight * 0.6)
        : window.innerHeight - 32;
    let lo = MIN_FONT;
    let hi = max;
    box.style.fontSize = `${hi}px`;
    if (el.offsetHeight > room) {
      for (let i = 0; i < 6; i++) {
        const mid = (lo + hi) / 2;
        box.style.fontSize = `${mid}px`;
        if (el.offsetHeight > room) hi = mid;
        else lo = mid;
      }
      box.style.fontSize = `${Math.floor(lo * 4) / 4}px`;
    }
  }, []);
  useLayoutEffect(() => {
    fit();
    // Re-fit once the letter font has loaded and whenever the sheet's width changes (layout settling, rotation).
    let cancelled = false;
    document.fonts?.ready.then(() => !cancelled && fit());
    let raf = requestAnimationFrame(() => (raf = requestAnimationFrame(fit))); // after the viewport settles
    const ro = new ResizeObserver(() => fit());
    if (sheet.current?.parentElement) ro.observe(sheet.current.parentElement);
    window.addEventListener("resize", fit);
    return () => {
      cancelled = true;
      cancelAnimationFrame(raf);
      ro.disconnect();
      window.removeEventListener("resize", fit);
    };
  }, [fit, text, flags.length, scanning, report]);

  // Place the popover under the active highlight, clamped inside the sheet (above it if there's no room below).
  const activeId = activeFlag?.id ?? null;
  const place = useCallback(() => {
    if (!activeId || !sheet.current) return setPos(null);
    const el = sheet.current.querySelector<HTMLElement>(`[data-flag="${CSS.escape(activeId)}"]`);
    if (!el) return setPos(null);
    const s = sheet.current.getBoundingClientRect();
    const rects = el.getClientRects();
    const first = rects[0] ?? el.getBoundingClientRect();
    const last = rects[rects.length - 1] ?? first; // a wrapped highlight: open under its last line
    const width = Math.min(320, s.width - 32);
    const flip = last.bottom + 190 > window.innerHeight && first.top > 200; // no room below: open above
    const anchor = flip ? first : last;
    const left = Math.max(16, Math.min(anchor.left - s.left, s.width - width - 16));
    setPos({
      top: flip ? first.top - s.top - 10 : last.bottom - s.top + 10,
      left,
      arrow: Math.max(12, Math.min(anchor.left - s.left - left + 12, width - 24)),
      flip,
    });
  }, [activeId]);
  useLayoutEffect(() => place(), [place, shown]);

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
        className="sheet relative z-10 min-h-[24rem] rounded-sm bg-paper px-6 py-5 shadow-[0_18px_40px_-18px_rgba(29,36,51,0.45)] sm:px-9"
      >
        {!shown && !pending && (
          <div className="flex min-h-[20rem] flex-col justify-center text-ink-soft">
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
              <div className="stamp-wrap pointer-events-none absolute right-4 top-12 z-10 opacity-90 sm:right-8" aria-hidden="true">
                <div
                  className="stamp select-none rounded-md border-[5px] px-4 py-2 text-center"
                  style={{ borderColor: STAMP[report.level].color, color: STAMP[report.level].color }}
                >
                  <div className="display text-2xl leading-none sm:text-3xl">{STAMP[report.level].word}</div>
                  <div className="mt-1 font-letter text-sm font-bold">risk {report.score}/100</div>
                </div>
              </div>
            )}

            {/* The stamp lands on top of the letter like a real rubber stamp (multiply-blended, so text stays
                readable), so no space is reserved for it: the whole letter fits on screen. */}
            <div className={scanning ? "mb-4 sm:max-w-[62%]" : "mb-3 max-w-[55%]"}>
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
              <img src={pending.imageUrl} alt="Your uploaded offer" className="mx-auto max-h-[calc(100svh-12rem)] max-w-full rounded border border-desk object-contain" />
            )}

            <div ref={textBox} className="whitespace-pre-wrap break-words font-letter text-[14px] leading-[1.55] sm:text-[15px]">
              {segments(text, flags).map((seg) => {
                if (!seg.mark) return <span key={seg.key}>{compactParagraphs(seg.text)}</span>;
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
