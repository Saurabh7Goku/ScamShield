"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { getAlert, getEval, getStats, type EvalResult, type Level, type Stats } from "@/lib/dashboard";

const PERIODS = [7, 30, 90] as const;
const LEVELS: { id: Level; name: string; color: string }[] = [
  { id: "high", name: "Likely scam", color: "#c8102e" },
  { id: "medium", name: "Be careful", color: "#d9770b" },
  { id: "low", name: "Looks legitimate", color: "#3d9a70" },
];
const CHANNEL: Record<string, string> = { whatsapp: "WhatsApp", telegram: "Telegram", email: "Email", website: "Website", unknown: "Not stated" };
const KIND = { upi: "UPI ID", phone: "Phone", email: "Email", domain: "Website" } as const;
const pct = (v: number | null | undefined) => (v === null || v === undefined ? "–" : `${Math.round(v * 100)}%`);
const shortDate = (iso: string) =>
  new Date(iso.length === 10 ? `${iso}T00:00:00` : iso).toLocaleDateString("en-IN", { day: "numeric", month: "short" });

function Card({ title, note, children, className = "" }: { title: string; note?: string; children: React.ReactNode; className?: string }) {
  return (
    <section className={`rounded-lg bg-paper p-5 ${className}`}>
      <h2 className="text-lg font-bold">{title}</h2>
      {note && <p className="mt-1 text-sm text-ink-soft">{note}</p>}
      <div className="mt-4">{children}</div>
    </section>
  );
}

function Tile({ value, label, sub }: { value: string; label: string; sub?: string }) {
  return (
    <div className="rounded-lg bg-paper p-5">
      <p className="display text-4xl tabular-nums">{value}</p>
      <p className="mt-1 font-semibold">{label}</p>
      {sub && <p className="text-sm text-ink-soft">{sub}</p>}
    </div>
  );
}

/** Offers checked per day, stacked by verdict. Likely scams sit on the baseline so the trend that matters is easiest to read. */
function DailyChart({ data }: { data: Stats["by_day"] }) {
  const [hover, setHover] = useState<number | null>(null);
  const totals = data.map((d) => d.high + d.medium + d.low);
  const max = Math.max(1, ...totals);
  const h = hover === null ? null : data[hover];
  return (
    <div>
      <ul className="mb-3 flex flex-wrap gap-4 text-sm" aria-label="Legend">
        {LEVELS.map((l) => (
          <li key={l.id} className="flex items-center gap-2">
            <span className="h-3 w-3 rounded-sm" style={{ background: l.color }} aria-hidden />
            {l.name}
          </li>
        ))}
      </ul>
      <div className="relative">
        <div className="absolute inset-x-0 top-0 border-t border-dashed border-desk-deep" aria-hidden />
        <span className="absolute -top-2.5 right-0 bg-paper pl-1 text-xs text-ink-soft">{max}</span>
        <div className="flex h-48 items-end gap-[2px] border-b border-ink/30 pt-2" onMouseLeave={() => setHover(null)}>
          {data.map((d, i) => (
            <div
              key={d.date}
              className="flex h-full min-w-0 flex-1 cursor-default flex-col-reverse gap-[2px] rounded-sm hover:bg-desk/40"
              onMouseEnter={() => setHover(i)}
              aria-label={`${shortDate(d.date)}: ${d.high} likely scams, ${d.medium} be careful, ${d.low} looks legitimate`}
            >
              {LEVELS.map((l) =>
                d[l.id] > 0 ? (
                  <div
                    key={l.id}
                    className="w-full first:rounded-b-none last:rounded-t-[4px]"
                    style={{ height: `${(d[l.id] / max) * 100}%`, background: l.color }}
                  />
                ) : null,
              )}
            </div>
          ))}
        </div>
        {h && hover !== null && (
          <div
            className="pointer-events-none absolute top-0 z-10 w-44 rounded-md bg-ink p-3 text-xs text-paper shadow-lg"
            style={{ left: `clamp(0px, calc(${((hover + 0.5) / data.length) * 100}% - 5.5rem), calc(100% - 11rem))` }}
          >
            <p className="font-bold">{shortDate(h.date)}</p>
            {LEVELS.map((l) => (
              <p key={l.id} className="mt-1 flex justify-between gap-2">
                <span className="flex items-center gap-1.5">
                  <span className="h-2 w-2 rounded-sm" style={{ background: l.color }} />
                  {l.name}
                </span>
                <span className="tabular-nums">{h[l.id]}</span>
              </p>
            ))}
          </div>
        )}
      </div>
      <div className="mt-1 flex justify-between text-xs text-ink-soft">
        <span>{shortDate(data[0].date)}</span>
        <span>Today</span>
      </div>
    </div>
  );
}

function Bars({ rows, color = "var(--color-ink)" }: { rows: { label: string; count: number }[]; color?: string }) {
  const max = Math.max(1, ...rows.map((r) => r.count));
  if (rows.length === 0) return <p className="text-sm text-ink-soft">Nothing yet in this period.</p>;
  return (
    <ul className="space-y-2.5">
      {rows.map((r) => (
        <li key={r.label}>
          <div className="flex justify-between gap-3 text-sm">
            <span>{r.label}</span>
            <span className="font-semibold tabular-nums">{r.count}</span>
          </div>
          <div className="mt-1 h-2 rounded-full bg-desk/60">
            <div className="h-2 rounded-full" style={{ width: `${(r.count / max) * 100}%`, background: color }} />
          </div>
        </li>
      ))}
    </ul>
  );
}

function BatchWarning({ days }: { days: number }) {
  const [lang, setLang] = useState<"en" | "hi">("en");
  const [alert, setAlert] = useState<{ key: string; text: string } | null>(null);
  const [copied, setCopied] = useState(false);
  const key = `${days}-${lang}`;
  useEffect(() => {
    let live = true;
    getAlert(days, lang, `${window.location.origin}/check`)
      .then((a) => live && setAlert({ key, text: a.text }))
      .catch(() => live && setAlert({ key, text: "" }));
    return () => {
      live = false;
    };
  }, [days, lang, key]);
  const text = alert?.key === key ? alert.text : null;
  return (
    <Card
      title="Warn the whole batch"
      note="One message built from these numbers. Send it to class groups or by email; it lists the scammer contacts to block."
      className="lg:col-span-2"
    >
      <div role="group" aria-label="Message language" className="inline-flex rounded-md bg-desk/60 p-0.5">
        {(["en", "hi"] as const).map((l) => (
          <button
            key={l}
            type="button"
            lang={l}
            aria-pressed={lang === l}
            onClick={() => setLang(l)}
            className={`rounded px-2.5 py-1 text-xs font-semibold ${lang === l ? "bg-paper shadow-sm" : "text-ink-soft hover:text-ink"}`}
          >
            {l === "en" ? "English" : "हिन्दी"}
          </button>
        ))}
      </div>
      <pre lang={lang} className="mt-3 max-h-80 overflow-auto whitespace-pre-wrap rounded-md bg-desk/40 p-4 font-sans text-sm leading-relaxed">
        {text ?? "Writing the message…"}
      </pre>
      {text && (
        <div className="mt-3 flex flex-wrap gap-2">
          <a
            href={`https://wa.me/?text=${encodeURIComponent(text)}`}
            target="_blank"
            rel="noreferrer"
            className="rounded-md bg-safe px-3 py-2 text-sm font-bold text-paper"
          >
            Send on WhatsApp
          </a>
          <a
            href={`mailto:?subject=${encodeURIComponent("Fake job and internship offers: please read")}&body=${encodeURIComponent(text)}`}
            className="rounded-md bg-ink px-3 py-2 text-sm font-bold text-paper"
          >
            Send by email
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
            {copied ? "Copied" : "Copy message"}
          </button>
        </div>
      )}
    </Card>
  );
}

function Accuracy({ results }: { results: Partial<Record<"rules" | "ai", EvalResult>> }) {
  const modes = (["ai", "rules"] as const).filter((m) => results[m]);
  if (modes.length === 0)
    return (
      <Card title="Accuracy check" note="No results yet. Run python -m eval.run --ai from the backend folder." >
        <span />
      </Card>
    );
  const first = results[modes[0]]!;
  return (
    <Card
      title={`Accuracy on ${first.cases} labelled offers`}
      note={`${first.scams} scams and ${first.genuine} genuine offers, re-run after every change. "Caught" means the verdict was Likely scam (score 60+).`}
      className="lg:col-span-2"
    >
      <div className="overflow-x-auto">
        <table className="w-full min-w-[34rem] text-left text-sm">
          <thead className="text-ink-soft">
            <tr className="border-b border-desk">
              <th className="py-2 pr-3 font-semibold">Mode</th>
              <th className="py-2 pr-3 font-semibold">Accuracy</th>
              <th className="py-2 pr-3 font-semibold">Scams caught</th>
              <th className="py-2 pr-3 font-semibold">At least warned</th>
              <th className="py-2 pr-3 font-semibold">Genuine called scam</th>
              <th className="py-2 font-semibold">Time per offer</th>
            </tr>
          </thead>
          <tbody>
            {modes.map((m) => {
              const r = results[m]!;
              return (
                <tr key={m} className="border-b border-desk last:border-0">
                  <td className="py-2.5 pr-3 font-semibold">{m === "ai" ? "Rules + on-device AI" : "Rules only"}</td>
                  <td className="display py-2.5 pr-3 text-2xl tabular-nums">{pct(r.accuracy)}</td>
                  <td className="py-2.5 pr-3 tabular-nums">
                    {r.confusion.scam_caught}/{r.scams} ({pct(r.recall)})
                  </td>
                  <td className="py-2.5 pr-3 tabular-nums">{pct(r.warned_rate)}</td>
                  <td className="py-2.5 pr-3 tabular-nums">
                    {r.confusion.genuine_flagged}/{r.genuine}
                  </td>
                  <td className="py-2.5 tabular-nums">{r.seconds_median}s median</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      {first.mistakes.length > 0 && (
        <details className="mt-4">
          <summary className="cursor-pointer text-sm font-semibold">
            Where it went wrong ({modes[0] === "ai" ? "rules + AI" : "rules only"}): {first.mistakes.length} offer
            {first.mistakes.length > 1 ? "s" : ""}
          </summary>
          <ul className="mt-2 space-y-1 text-sm">
            {first.mistakes.map((m) => (
              <li key={m.id}>
                <span className="font-letter">{m.id}</span> {m.label === "scam" ? "scam" : "genuine offer"} ({m.kind.replace(/_/g, " ")}) scored{" "}
                {m.score}
              </li>
            ))}
          </ul>
        </details>
      )}
      <p className="mt-3 text-xs text-ink-soft">Last run {new Date(first.ran_at).toLocaleString("en-IN")}.</p>
    </Card>
  );
}

export default function Dashboard() {
  const [days, setDays] = useState<number>(30);
  const [stats, setStats] = useState<Stats | null>(null);
  const [evalResults, setEval] = useState<Partial<Record<"rules" | "ai", EvalResult>>>({});
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let live = true;
    const load = () =>
      getStats(days)
        .then((s) => live && (setStats(s), setError(null)))
        .catch((e: Error) => live && setError(e.message));
    load();
    // New checks (web or Telegram) show up when you come back to this tab, and every 30 seconds while it's open.
    const onFocus = () => document.visibilityState === "visible" && load();
    const timer = setInterval(onFocus, 30_000);
    document.addEventListener("visibilitychange", onFocus);
    return () => {
      clearInterval(timer);
      document.removeEventListener("visibilitychange", onFocus);
      live = false;
    };
  }, [days]);
  useEffect(() => {
    getEval().then(setEval).catch(() => undefined);
  }, []);

  const s = stats?.days === days ? stats : null;
  const scamShare = s && s.total ? Math.round((s.levels.high / s.total) * 100) : 0;
  const topContacts = s?.identifiers.filter((i) => i.kind !== "domain") ?? [];

  return (
    <div className="mx-auto max-w-7xl px-4 pb-16 pt-8 sm:px-8">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-sm font-semibold text-ink-soft">
            <Link href="/" className="hover:text-ink">ScamShield</Link> for colleges
          </p>
          <h1 className="display text-4xl sm:text-5xl">Placement cell</h1>
          <p className="mt-2 max-w-2xl text-lg text-ink-soft">
            Which fake offers are reaching your students. Offer text, student names and numbers are never stored.
          </p>
        </div>
        <div role="group" aria-label="Period" className="inline-flex rounded-md bg-paper p-1">
          {PERIODS.map((p) => (
            <button
              key={p}
              type="button"
              aria-pressed={days === p}
              onClick={() => setDays(p)}
              className={`rounded px-3 py-1.5 text-sm font-semibold ${days === p ? "bg-ink text-paper" : "text-ink-soft hover:text-ink"}`}
            >
              {p} days
            </button>
          ))}
        </div>
      </header>

      {error && <p role="alert" className="mt-6 rounded-lg bg-paper p-4 font-semibold text-stamp">{error}</p>}
      {s && s.demo > 0 && (
        <p className="mt-6 rounded-lg border-2 border-dashed border-caution bg-paper p-3 text-sm">
          <b>Includes {s.demo} demo checks</b> so the dashboard has something to show. Remove them with{" "}
          <code className="font-letter">python -m app.stats --clear-demo</code>.
        </p>
      )}

      {!s && !error && <p className="mt-10 text-ink-soft">Loading…</p>}
      {s && (
        <>
          <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <Tile value={String(s.total)} label="Offers checked" sub={`${s.sources.telegram ?? 0} via Telegram, ${s.hindi} in Hindi`} />
            <Tile value={String(s.levels.high)} label="Likely scams" sub={`${scamShare}% of all checks`} />
            <Tile value={String(s.levels.medium)} label="Told to verify first" sub="Risky signs, not conclusive" />
            <Tile value={String(topContacts.filter((i) => i.count > 1).length)} label="Repeat scammer contacts" sub="Seen in more than one scam" />
          </div>

          <div className="mt-4 grid gap-4 lg:grid-cols-2">
            <Card title="Offers checked per day, by verdict" className="lg:col-span-2">
              {s.total ? <DailyChart data={s.by_day} /> : <p className="text-sm text-ink-soft">No checks in this period yet.</p>}
            </Card>

            <Card title="Scam patterns" note="Which playbook the likely scams follow.">
              <Bars rows={s.patterns.map((p) => ({ label: p.name, count: p.count }))} color="#c8102e" />
            </Card>
            <Card title="Red flags seen most" note="Across offers rated Be careful or Likely scam.">
              <Bars rows={s.flags.map((f) => ({ label: f.title, count: f.count }))} />
            </Card>

            <Card title="Scammer contacts to block" note="From likely-scam offers only. Share these with students and the cyber cell.">
              {topContacts.length === 0 ? (
                <p className="text-sm text-ink-soft">None yet.</p>
              ) : (
                <table className="w-full text-left text-sm">
                  <thead className="text-ink-soft">
                    <tr className="border-b border-desk">
                      <th className="py-1.5 pr-2 font-semibold">Contact</th>
                      <th className="py-1.5 pr-2 font-semibold">Type</th>
                      <th className="py-1.5 pr-2 text-right font-semibold">Scams</th>
                      <th className="py-1.5 text-right font-semibold">Last seen</th>
                    </tr>
                  </thead>
                  <tbody>
                    {topContacts.map((i) => (
                      <tr key={i.kind + i.value} className="border-b border-desk last:border-0">
                        <td className="break-all py-1.5 pr-2 font-letter">{i.value}</td>
                        <td className="py-1.5 pr-2">{KIND[i.kind]}</td>
                        <td className="py-1.5 pr-2 text-right font-semibold tabular-nums">{i.count}</td>
                        <td className="py-1.5 text-right text-ink-soft">{shortDate(i.last_seen)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </Card>
            <div className="grid gap-4">
              <Card title="Companies being impersonated">
                <Bars rows={s.companies.map((c) => ({ label: c.name, count: c.count }))} />
              </Card>
              <Card title="Where the offers arrived">
                <Bars rows={s.channels.map((c) => ({ label: CHANNEL[c.name] ?? c.name, count: c.count }))} />
              </Card>
            </div>

            <BatchWarning days={days} />
            <Accuracy results={evalResults} />
          </div>
        </>
      )}
    </div>
  );
}
