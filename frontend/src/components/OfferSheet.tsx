"use client";

import type { Indicator, Report } from "@/lib/types";

type Segment = { text: string; mark?: Indicator };

/** Split the offer into plain and highlighted pieces. Overlapping spans keep the first (most severe) one. */
function segments(text: string, indicators: Indicator[]): Segment[] {
  const spans = indicators
    .filter((i) => i.start !== null && i.end !== null && i.end! > i.start!)
    .sort((a, b) => a.start! - b.start!);
  const out: Segment[] = [];
  let cursor = 0;
  for (const s of spans) {
    if (s.start! < cursor) continue;
    if (s.start! > cursor) out.push({ text: text.slice(cursor, s.start!) });
    out.push({ text: text.slice(s.start!, s.end!), mark: s });
    cursor = s.end!;
  }
  if (cursor < text.length) out.push({ text: text.slice(cursor) });
  return out;
}

const STAMP = {
  high: { word: "LIKELY SCAM", color: "var(--color-stamp)" },
  medium: { word: "VERIFY FIRST", color: "var(--color-caution)" },
  low: { word: "LOOKS GENUINE", color: "var(--color-safe)" },
} as const;

export function OfferSheet({ report, loading }: { report: Report | null; loading: boolean }) {
  return (
    <div className="relative min-h-[28rem] rounded-sm bg-paper px-7 py-8 shadow-[0_18px_40px_-18px_rgba(29,36,51,0.45)] sm:px-10">
      {!report && !loading && (
        <div className="flex min-h-[24rem] flex-col justify-center text-ink-soft">
          <p className="font-letter text-lg leading-relaxed">
            Your offer will appear here, with every suspicious line marked like a highlighter on paper.
          </p>
          <p className="mt-4 text-sm">Hover a highlight to see why it was flagged.</p>
        </div>
      )}

      {loading && (
        <div className="flex min-h-[24rem] items-center justify-center" role="status">
          <p className="font-letter text-lg text-ink-soft motion-safe:animate-pulse">Reading the offer line by line…</p>
        </div>
      )}

      {report && !loading && (
        <>
          <div
            className="stamp pointer-events-none absolute right-5 top-6 select-none rounded-md border-[5px] px-4 py-2 text-center sm:right-8"
            style={{ borderColor: STAMP[report.level].color, color: STAMP[report.level].color }}
            aria-hidden="true"
          >
            <div className="display text-2xl leading-none sm:text-3xl">{STAMP[report.level].word}</div>
            <div className="mt-1 font-letter text-sm font-bold">risk {report.score}/100</div>
          </div>
          <p className="mb-5 min-h-24 max-w-[50%] text-sm text-ink-soft sm:min-h-20">
            {report.input_type === "text" ? "Pasted offer" : report.input_type === "pdf" ? "Offer letter (PDF)" : report.input_type === "image" ? "Text read from your screenshot" : "Text from the website"}
            {report.truncated && ", first 20,000 characters analysed"}
          </p>
          <div className="whitespace-pre-wrap break-words font-letter text-[15px] leading-[1.85] sm:text-base">
            {segments(report.text, report.indicators).map((seg, i) =>
              seg.mark ? (
                <mark key={i} className={`mark-${seg.mark.severity} text-ink`} title={`${seg.mark.title}: ${seg.mark.explanation}`}>
                  {seg.text}
                </mark>
              ) : (
                <span key={i}>{seg.text}</span>
              ),
            )}
          </div>
        </>
      )}
    </div>
  );
}
