"use client";

import { useRef, useState } from "react";
import type { AnalyzeInput } from "@/lib/api";
import type { Sample } from "@/lib/types";

type Tab = "text" | "file" | "url";
const TABS: { id: Tab; label: string }[] = [
  { id: "text", label: "Paste text" },
  { id: "file", label: "Upload letter or screenshot" },
  { id: "url", label: "Website link" },
];
const ACCEPT = "application/pdf,image/png,image/jpeg,image/webp";

export function InputPanel({
  samples,
  loading,
  onSubmit,
}: {
  samples: Sample[];
  loading: boolean;
  onSubmit: (input: AnalyzeInput) => void;
}) {
  const [tab, setTab] = useState<Tab>("text");
  const [text, setText] = useState("");
  const [url, setUrl] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [dragging, setDragging] = useState(false);
  const fileInput = useRef<HTMLInputElement>(null);

  const ready = tab === "text" ? text.trim() !== "" : tab === "url" ? url.trim() !== "" : file !== null;

  function submit(e: React.FormEvent) {
    e.preventDefault();
    if (!ready || loading) return;
    onSubmit(tab === "text" ? { text } : tab === "url" ? { url } : { file: file! });
  }

  return (
    <form onSubmit={submit} className="rounded-lg bg-paper p-5 shadow-[0_1px_0_var(--color-desk-deep)]">
      <div role="tablist" aria-label="How do you want to share the offer?" className="flex flex-wrap gap-1 border-b border-desk-deep">
        {TABS.map((t) => (
          <button
            key={t.id}
            type="button"
            role="tab"
            aria-selected={tab === t.id}
            onClick={() => setTab(t.id)}
            className={`-mb-px border-b-[3px] px-3 py-2 text-sm font-semibold transition-colors ${
              tab === t.id ? "border-ink text-ink" : "border-transparent text-ink-soft hover:text-ink"
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      <div className="pt-4">
        {tab === "text" && (
          <>
            <label htmlFor="offer-text" className="sr-only">Offer text</label>
            <textarea
              id="offer-text"
              value={text}
              onChange={(e) => setText(e.target.value)}
              rows={9}
              placeholder="Paste the WhatsApp message, email or offer letter here…"
              className="w-full resize-y rounded-md border border-desk-deep bg-desk/30 p-3 font-letter text-[15px] leading-relaxed placeholder:text-ink-soft/70 focus:border-ink focus:outline-none"
            />
            {samples.length > 0 && (
              <div className="mt-3 flex flex-wrap items-center gap-2 text-sm">
                <span className="text-ink-soft">No offer handy? Try</span>
                {samples.map((s) => (
                  <button
                    key={s.id}
                    type="button"
                    onClick={() => setText(s.text)}
                    className="rounded-full border border-desk-deep px-3 py-1 hover:border-ink"
                  >
                    {s.title}
                  </button>
                ))}
              </div>
            )}
          </>
        )}

        {tab === "file" && (
          <div
            onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
            onDragLeave={() => setDragging(false)}
            onDrop={(e) => {
              e.preventDefault();
              setDragging(false);
              const f = e.dataTransfer.files[0];
              if (f) setFile(f);
            }}
            className={`flex min-h-52 flex-col items-center justify-center gap-3 rounded-md border-2 border-dashed p-6 text-center ${
              dragging ? "border-ink bg-desk/50" : "border-desk-deep"
            }`}
          >
            <p className="font-semibold">{file ? file.name : "Drop the offer letter (PDF) or a screenshot here"}</p>
            <p className="text-sm text-ink-soft">PDF, PNG, JPG or WEBP, up to 10 MB. Scanned letters and WhatsApp screenshots work too.</p>
            <button
              type="button"
              onClick={() => fileInput.current?.click()}
              className="rounded-md border border-ink px-4 py-2 text-sm font-semibold hover:bg-desk/60"
            >
              {file ? "Choose a different file" : "Choose file"}
            </button>
            <input
              ref={fileInput}
              type="file"
              accept={ACCEPT}
              className="sr-only"
              onChange={(e) => setFile(e.target.files?.[0] ?? null)}
            />
          </div>
        )}

        {tab === "url" && (
          <>
            <label htmlFor="offer-url" className="mb-2 block text-sm text-ink-soft">
              Link to the job post or the &ldquo;company&rdquo; website
            </label>
            <input
              id="offer-url"
              type="url"
              value={url}
              onChange={(e) => setUrl(e.target.value)}
              placeholder="https://"
              className="w-full rounded-md border border-desk-deep bg-desk/30 p-3 font-letter focus:border-ink focus:outline-none"
            />
          </>
        )}
      </div>

      <button
        type="submit"
        disabled={!ready || loading}
        className="mt-5 w-full rounded-md bg-ink px-5 py-3 font-semibold text-paper transition-opacity disabled:opacity-40"
      >
        {loading ? "Checking 11 red flags and reading with AI…" : "Check this offer"}
      </button>
    </form>
  );
}
