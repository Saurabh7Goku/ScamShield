"use client";

import { setDraftLang, type Lang } from "@/lib/lang";

const OPTIONS: [Lang, string, string][] = [
  ["en", "English", "en"],
  ["hi", "हिन्दी", "hi"],
];

/** English / Hindi switch for the drafts. Shared: changing it here changes every draft on the page. */
export function LangToggle({ lang }: { lang: Lang }) {
  return (
    <div role="group" aria-label="Language of the messages" className="inline-flex rounded-md bg-desk/60 p-0.5">
      {OPTIONS.map(([id, label, htmlLang]) => (
        <button
          key={id}
          type="button"
          lang={htmlLang}
          aria-pressed={lang === id}
          onClick={() => setDraftLang(id)}
          className={`rounded px-2.5 py-1 text-xs font-semibold transition-colors ${
            lang === id ? "bg-paper text-ink shadow-sm" : "text-ink-soft hover:text-ink"
          }`}
        >
          {label}
        </button>
      ))}
    </div>
  );
}
