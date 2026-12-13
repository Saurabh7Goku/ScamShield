import type { Indicator, Report, Severity } from "@/lib/types";

const LEVEL_COLOR = { high: "var(--color-stamp)", medium: "var(--color-caution)", low: "var(--color-safe)" } as const;
const SEVERITY_LABEL: Record<Severity, string> = { critical: "Critical", high: "High", medium: "Medium", low: "Low" };
const SEVERITY_SWATCH: Record<Severity, string> = {
  critical: "mark-critical",
  high: "mark-high",
  medium: "mark-medium",
  low: "mark-low",
};

/** A 0–100 ruler with the three bands, like the scale on an inspection report. */
function RiskRuler({ score, level }: { score: number; level: Report["level"] }) {
  return (
    <div>
      <div className="relative h-3 overflow-hidden rounded-full bg-desk">
        <div className="absolute inset-y-0 left-0 w-[30%] bg-safe/25" />
        <div className="absolute inset-y-0 left-[30%] w-[30%] bg-caution/25" />
        <div className="absolute inset-y-0 left-[60%] w-[40%] bg-stamp/25" />
        <div
          className="absolute inset-y-0 left-0 rounded-full"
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

export function Verdict({ report }: { report: Report }) {
  const flags = report.indicators;
  return (
    <section aria-labelledby="verdict-heading" className="rounded-lg bg-paper p-5">
      <div className="flex items-baseline justify-between gap-4">
        <h2 id="verdict-heading" className="display text-3xl" style={{ color: LEVEL_COLOR[report.level] }}>
          {report.label}
        </h2>
        <p className="display text-4xl tabular-nums">
          {report.score}
          <span className="text-base font-semibold text-ink-soft">/100</span>
        </p>
      </div>
      <div className="mt-3">
        <RiskRuler score={report.score} level={report.level} />
      </div>
      <p className="mt-4 leading-relaxed">{report.summary}</p>
      <p className="mt-2 text-sm text-ink-soft">
        {report.ai_used
          ? report.ai_provider === "local"
            ? "Checked by 11 red-flag rules and the on-device AI model. Your offer never left this computer."
            : "Checked by 11 red-flag rules and Claude AI."
          : "AI model offline: this result comes from the 11 red-flag rules only."}
      </p>

      {flags.length > 0 && (
        <div className="mt-6">
          <h3 className="text-lg font-bold">
            {flags.length} red flag{flags.length > 1 ? "s" : ""} found
          </h3>
          <ul className="mt-3 divide-y divide-desk">
            {flags.map((f: Indicator) => (
              <li key={f.id} className="py-3">
                <div className="flex items-start gap-3">
                  <span className={`${SEVERITY_SWATCH[f.severity]} mt-0.5 shrink-0 text-xs font-bold`}>
                    {SEVERITY_LABEL[f.severity]}
                  </span>
                  <div className="min-w-0">
                    <p className="font-semibold">
                      {f.title}
                      <span className="ml-2 text-xs font-normal text-ink-soft">
                        {f.source === "rule" ? "red-flag rule" : "AI"}
                      </span>
                    </p>
                    <p className="mt-0.5 text-sm text-ink-soft">{f.explanation}</p>
                    {f.evidence && <p className="mt-1 font-letter text-sm">&ldquo;{f.evidence}&rdquo;</p>}
                  </div>
                </div>
              </li>
            ))}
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
