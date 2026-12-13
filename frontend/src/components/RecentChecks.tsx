"use client";

import type { RecentCheck } from "@/lib/history";

const DOT = { high: "bg-stamp", medium: "bg-caution", low: "bg-safe" } as const;

function ago(at: number): string {
  const m = Math.round((Date.now() - at) / 60000);
  if (m < 1) return "just now";
  if (m < 60) return `${m} min ago`;
  const h = Math.round(m / 60);
  return h < 24 ? `${h} h ago` : `${Math.round(h / 24)} d ago`;
}

export function RecentChecks({
  items,
  onOpen,
  onClear,
}: {
  items: RecentCheck[];
  onOpen: (c: RecentCheck) => void;
  onClear: () => void;
}) {
  if (items.length === 0) return null;
  return (
    <section aria-labelledby="recent-heading" className="rounded-lg bg-paper/70 p-4">
      <div className="flex items-center justify-between">
        <h2 id="recent-heading" className="text-sm font-bold">Your recent checks</h2>
        <button type="button" onClick={onClear} className="text-xs text-ink-soft underline-offset-2 hover:underline">
          Clear
        </button>
      </div>
      <p className="mt-0.5 text-xs text-ink-soft">Saved only in this browser.</p>
      <ul className="mt-2 space-y-1">
        {items.map((c) => (
          <li key={c.id}>
            <button
              type="button"
              onClick={() => onOpen(c)}
              className="flex w-full items-center gap-3 rounded-md px-2 py-1.5 text-left text-sm hover:bg-paper"
            >
              <span className={`h-2.5 w-2.5 shrink-0 rounded-full ${DOT[c.report.level]}`} aria-hidden />
              <span className="w-8 shrink-0 font-bold tabular-nums">{c.report.score}</span>
              <span className="min-w-0 flex-1 truncate text-ink-soft">
                {c.report.claimed_company ? `${c.report.claimed_company}: ` : ""}
                {c.report.text.replace(/\s+/g, " ").slice(0, 70)}
              </span>
              <span className="shrink-0 text-xs text-ink-soft">{ago(c.at)}</span>
            </button>
          </li>
        ))}
      </ul>
    </section>
  );
}
