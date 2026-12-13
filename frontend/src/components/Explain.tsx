import type { Report, ScamType, ScoreBreakdown } from "@/lib/types";

/** The scam's playbook as a timeline, with the stage this message has reached marked. */
function Playbook({ scam }: { scam: ScamType }) {
  return (
    <div>
      <h3 className="text-lg font-bold">This looks like a {scam.name.toLowerCase()}</h3>
      <p className="mt-1 text-sm text-ink-soft">
        {scam.source === "ai"
          ? "Pattern recognised by the AI model."
          : `Matched on: ${scam.matched_signals.join(", ").toLowerCase()}.`}
      </p>
      <ol className="mt-4 space-y-0">
        {scam.stages.map((stage, i) => {
          const done = i < scam.current_stage;
          const here = i === scam.current_stage;
          return (
            <li key={stage} className="relative flex gap-3 pb-4 last:pb-0">
              {i < scam.stages.length - 1 && (
                <span aria-hidden className="absolute left-[11px] top-6 h-full w-0.5 bg-desk-deep" />
              )}
              <span
                aria-hidden
                className={`relative z-10 grid h-6 w-6 shrink-0 place-items-center rounded-full text-xs font-bold ${
                  here ? "bg-stamp text-paper" : done ? "bg-ink text-paper" : "border-2 border-desk-deep bg-paper text-ink-soft"
                }`}
              >
                {i + 1}
              </span>
              <p className={here ? "font-semibold" : done ? "" : "text-ink-soft"}>
                {stage}
                {here && <span className="ml-2 rounded bg-stamp/10 px-1.5 py-0.5 text-xs font-bold text-stamp">This message</span>}
              </p>
            </li>
          );
        })}
      </ol>
      <div className="mt-4 rounded-md border-l-4 border-stamp bg-stamp/5 p-3">
        <p className="text-sm font-bold">What they&rsquo;ll probably ask for next</p>
        <p className="mt-1 text-sm leading-relaxed">{scam.next_move}</p>
      </div>
    </div>
  );
}

/** Every point of the score, accounted for. */
function ScoreMath({ b }: { b: ScoreBreakdown }) {
  return (
    <div>
      <h3 className="text-lg font-bold">How the score was calculated</h3>
      <table className="mt-3 w-full text-sm">
        <tbody className="divide-y divide-desk">
          {b.rule_points.map((p) => (
            <tr key={p.id}>
              <td className="py-1.5 pr-3">{p.title}</td>
              <td className="py-1.5 text-right font-letter tabular-nums">+{p.points}</td>
            </tr>
          ))}
          <tr className="font-semibold">
            <td className="py-1.5 pr-3">
              Red-flag rules{b.rule_points.reduce((s, p) => s + p.points, 0) > 100 ? " (capped at 100)" : ""}
            </td>
            <td className="py-1.5 text-right font-letter tabular-nums">{b.rule_score}</td>
          </tr>
          {b.ai_risk !== null && (
            <tr className="font-semibold">
              <td className="py-1.5 pr-3">AI model&rsquo;s own risk estimate</td>
              <td className="py-1.5 text-right font-letter tabular-nums">{b.ai_risk}</td>
            </tr>
          )}
        </tbody>
      </table>
      <p className="mt-3 rounded-md bg-desk/60 p-3 font-letter text-sm leading-relaxed">
        {b.ai_risk !== null ? (
          <>
            {Math.round(b.rule_weight * 100)}% × {b.rule_score} + {Math.round(b.ai_weight * 100)}% × {b.ai_risk} = {b.blended}
          </>
        ) : (
          <>Rules only (AI offline) = {b.blended}</>
        )}
        {b.critical_floor !== null && (
          <>
            <br />
            Raised to {b.critical_floor}: a critical red flag always means at least {b.critical_floor}.
          </>
        )}
        <br />
        <strong>Final score: {b.final}/100</strong>
      </p>
    </div>
  );
}

export function Explain({ report }: { report: Report }) {
  const { scam_type, breakdown, ai_reasoning, legit_signals } = report;
  if (!scam_type && !breakdown && ai_reasoning.length === 0 && legit_signals.length === 0) return null;
  return (
    <section aria-labelledby="why-heading" className="space-y-7 rounded-lg bg-paper p-5">
      <h2 id="why-heading" className="display text-2xl">Why this verdict</h2>

      {scam_type && <Playbook scam={scam_type} />}

      {ai_reasoning.length > 0 && (
        <div>
          <h3 className="text-lg font-bold">How the AI reasoned</h3>
          <ol className="mt-3 list-decimal space-y-2 pl-5 leading-relaxed marker:font-bold marker:text-ink-soft">
            {ai_reasoning.map((step) => (
              <li key={step}>{step}</li>
            ))}
          </ol>
        </div>
      )}

      {legit_signals.length > 0 && (
        <div>
          <h3 className="text-lg font-bold">
            {report.level === "low" ? "Signs it’s genuine" : "Why it might look convincing"}
          </h3>
          {report.level !== "low" && (
            <p className="mt-1 text-sm text-ink-soft">Scammers copy these details to earn your trust. They don&rsquo;t outweigh the red flags.</p>
          )}
          <ul className="mt-3 space-y-1.5">
            {legit_signals.map((s) => (
              <li key={s} className="flex gap-2">
                <span aria-hidden className={report.level === "low" ? "text-safe" : "text-ink-soft"}>
                  {report.level === "low" ? "✓" : "–"}
                </span>
                {s}
              </li>
            ))}
          </ul>
        </div>
      )}

      {breakdown && <ScoreMath b={breakdown} />}
    </section>
  );
}
