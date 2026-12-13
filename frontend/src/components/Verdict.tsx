"use client";

import { useState } from "react";
import { LangToggle } from "@/components/LangToggle";
import { useDraftLang } from "@/lib/lang";
import { useCountUp } from "@/lib/motion";
import { warningText, whatsappLink } from "@/lib/share";
import type { Indicator, Report, Severity } from "@/lib/types";

const LEVEL_COLOR = { high: "var(--color-stamp)", medium: "var(--color-caution)", low: "var(--color-safe)" } as const;
const SEVERITY_LABEL: Record<Severity, string> = { critical: "Critical", high: "High", medium: "Medium", low: "Low" };

/** A 0–100 ruler with the three bands, like the scale on an inspection report. */
function RiskRuler({ score, level }: { score: number; level: Report["level"] }) {
  return (
    <div>
      <div className="relative h-3 overflow-hidden rounded-full bg-desk">
        <div className="absolute inset-y-0 left-0 w-[30%] bg-safe/25" />
        <div className="absolute inset-y-0 left-[30%] w-[30%] bg-caution/25" />
        <div className="absolute inset-y-0 left-[60%] w-[40%] bg-stamp/25" />
        <div
          className="ruler-fill absolute inset-y-0 left-0 rounded-full"
          style={{ width: `${score}%`, background: LEVEL_COLOR[level] }}
        />
      </div>
      <div className="mt-1 flex justify-between text-xs text-ink-soft">
        <span>0 safe</span>
        <span>30</span>
        <span>60</span>
        <span>100 scam</span>
      </div>
    </div>
  );
}

/** Share a warning with friends: the most useful thing a student can do after spotting a scam. */
function WarnFriends({ report }: { report: Report }) {
  const [copied, setCopied] = useState(false);
  const lang = useDraftLang(report.lang);
  const text = lang === "hi" ? report.warning_hi : warningText(report);
  return (
    <div className="mt-5 flex flex-wrap items-center gap-2">
      <a
        href={whatsappLink(text)}
        target="_blank"
        rel="noreferrer"
        className="inline-flex items-center gap-2 rounded-md bg-[#1f8a5b] px-4 py-2 text-sm font-bold text-paper hover:bg-[#18724a]"
      >
        <svg aria-hidden viewBox="0 0 24 24" className="h-4 w-4 fill-current">
          <path d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2Zm5.2 14.2c-.2.6-1.3 1.2-1.8 1.2-.5.1-1 .1-3.3-.8-2.7-1.1-4.4-3.9-4.6-4.1-.1-.2-1.1-1.4-1.1-2.7s.7-1.9.9-2.2c.2-.3.5-.3.7-.3h.5c.2 0 .4 0 .6.5l.8 2c.1.2.1.4 0 .5l-.4.6-.4.4c-.1.2-.3.3-.1.6.2.3.8 1.3 1.7 2.1 1.2 1 2.1 1.3 2.4 1.5.3.1.5.1.6-.1l.9-1c.2-.3.4-.2.6-.1l1.9.9c.3.1.5.2.5.3.1.2.1.7-.1 1.4Z" />
        </svg>
        Warn your friends on WhatsApp
      </a>
      <button
        type="button"
        onClick={() =>
          navigator.clipboard.writeText(text).then(() => {
            setCopied(true);
            setTimeout(() => setCopied(false), 1500);
          })
        }
        className="rounded-md border border-desk-deep px-3 py-2 text-sm font-semibold hover:border-ink"
      >
        {copied ? "Warning copied" : "Copy warning"}
      </button>
      <LangToggle lang={lang} />
    </div>
  );
}

export function Verdict({ report, onFlag }: { report: Report; onFlag: (id: string) => void }) {
  const flags = report.indicators;
  const score = useCountUp(report.score, 1000, 250);
  const [flashed, setFlashed] = useState<string | null>(null);
  return (
    <section aria-labelledby="verdict-heading" className="rounded-lg bg-paper p-5">
      <div className="flex items-baseline justify-between gap-4">
        <h2 id="verdict-heading" className="display text-3xl" style={{ color: LEVEL_COLOR[report.level] }}>
          {report.label}
        </h2>
        <p className="display text-5xl tabular-nums" aria-label={`Risk ${report.score} out of 100`}>
          {score}
          <span className="text-base font-semibold text-ink-soft">/100</span>
        </p>
      </div>
      <div className="mt-3">
        <RiskRuler score={score} level={report.level} />
      </div>
      <p className="mt-4 leading-relaxed">{report.summary}</p>
      <p className="mt-2 text-sm text-ink-soft">
        {report.ai_used
          ? report.ai_provider === "local"
            ? "Checked by our red-flag rules and the on-device AI model. Your offer never left this computer."
            : "Checked by our red-flag rules and Claude AI."
          : "AI model offline: this result comes from the red-flag rules only."}
      </p>
      {report.seen_before?.length > 0 && (
        <div className="mt-5 rounded-md border-l-4 border-stamp bg-stamp/5 p-3 text-sm">
          <p className="font-bold">Seen before on this device: likely the same scammer with a new message</p>
          <ul className="mt-1 space-y-0.5">
            {report.seen_before.map((s) => (
              <li key={s.kind + s.value}>
                <span className="font-letter">{s.value}</span> was in {s.count} earlier likely-scam check{s.count > 1 ? "s" : ""}{" "}
                (first {new Date(s.first_seen).toLocaleDateString("en-IN", { day: "numeric", month: "short" })})
              </li>
            ))}
          </ul>
        </div>
      )}

      {report.level !== "low" && <WarnFriends report={report} />}

      {flags.length > 0 && (
        <div className="mt-6">
          <h3 className="text-lg font-bold">
            {flags.length} red flag{flags.length > 1 ? "s" : ""} found
          </h3>
          <ul className="mt-2 divide-y divide-desk">
            {flags.map((f: Indicator, i) => {
              const onSheet = f.start !== null;
              const body = (
                <div className="flex items-start gap-3">
                  <span className={`pin pin-${f.severity} mt-1 shrink-0 text-base`} aria-hidden>
                    {i + 1}
                  </span>
                  <div className="min-w-0">
                    <p className="font-semibold">
                      {f.title}
                      <span className="ml-2 text-xs font-normal text-ink-soft">
                        {SEVERITY_LABEL[f.severity]} · {f.source === "rule" ? "red-flag rule" : "AI"}
                      </span>
                    </p>
                    <p className="mt-0.5 text-sm text-ink-soft">{f.explanation}</p>
                    {f.evidence && <p className="mt-1 font-letter text-sm">&ldquo;{f.evidence}&rdquo;</p>}
                  </div>
                </div>
              );
              return (
                <li key={f.id} className={flashed === f.id ? "flash rounded-md" : ""}>
                  {onSheet ? (
                    <button
                      type="button"
                      data-flag-link
                      onClick={() => {
                        onFlag(f.id);
                        setFlashed(f.id);
                      }}
                      className="w-full rounded-md px-2 py-3 text-left hover:bg-desk/50"
                      aria-label={`Show red flag ${i + 1} on the offer: ${f.title}`}
                    >
                      {body}
                    </button>
                  ) : (
                    <div className="px-2 py-3">{body}</div>
                  )}
                </li>
              );
            })}
          </ul>
        </div>
      )}
    </section>
  );
}

export function NextSteps({ items }: { items: string[] }) {
  return (
    <section aria-labelledby="steps-heading" className="rounded-lg bg-paper p-5">
      <h2 id="steps-heading" className="text-lg font-bold">What to do next</h2>
      <ul className="mt-3 list-disc space-y-2 pl-5 leading-relaxed marker:text-ink-soft">
        {items.map((r) => (
          <li key={r}>{r}</li>
        ))}
      </ul>
    </section>
  );
}
