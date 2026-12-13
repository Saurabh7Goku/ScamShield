"use client";

import { useState } from "react";
import { LangToggle } from "@/components/LangToggle";
import { useDraftLang } from "@/lib/lang";
import type { Report } from "@/lib/types";

function CopyButton({ text, label = "Copy" }: { text: string; label?: string }) {
  const [copied, setCopied] = useState(false);
  return (
    <button
      type="button"
      onClick={() => {
        navigator.clipboard.writeText(text).then(() => {
          setCopied(true);
          setTimeout(() => setCopied(false), 1500);
        });
      }}
      className="shrink-0 rounded-md border border-desk-deep px-2.5 py-1 text-xs font-semibold hover:border-ink"
    >
      {copied ? "Copied" : label}
    </button>
  );
}

const GROUPS: { key: keyof Report["evidence"]; label: string }[] = [
  { key: "upi_ids", label: "UPI IDs" },
  { key: "phones", label: "Phone numbers" },
  { key: "emails", label: "Email addresses" },
  { key: "links", label: "Websites and links" },
  { key: "amounts", label: "Amounts mentioned" },
];

export function ScammerDetails({ report }: { report: Report }) {
  const groups = GROUPS.filter((g) => report.evidence[g.key].length > 0);
  if (groups.length === 0) return null;
  return (
    <section aria-labelledby="details-heading" className="rounded-lg bg-paper p-5">
      <h2 id="details-heading" className="text-lg font-bold">
        {report.level === "low" ? "Contact details in this offer" : "Scammer details to report"}
      </h2>
      <p className="mt-1 text-sm text-ink-soft">
        {report.level === "low"
          ? "Check these match the company's official website."
          : "Police and your bank ask for exactly these. Keep them, even after blocking the sender."}
      </p>
      <dl className="mt-4 space-y-3">
        {groups.map((g) => (
          <div key={g.key}>
            <dt className="text-sm font-semibold">{g.label}</dt>
            <dd className="mt-1 flex flex-wrap gap-2">
              {report.evidence[g.key].map((v) => (
                <span key={v} className="flex items-center gap-2 rounded-md bg-desk/50 py-1 pl-3 pr-1 font-letter text-sm">
                  <span className="break-all">{v}</span>
                  <CopyButton text={v} />
                </span>
              ))}
            </dd>
          </div>
        ))}
      </dl>
    </section>
  );
}

type Draft = "complaint" | "reply";

export function ActionKit({ report }: { report: Report }) {
  const [open, setOpen] = useState<Draft>("complaint");
  const lang = useDraftLang(report.lang);
  if (report.level === "low") return null;
  const hi = lang === "hi";
  const text = open === "complaint" ? (hi ? report.complaint_hi : report.complaint) : hi ? report.safe_reply_hi : report.safe_reply;
  return (
    <section aria-labelledby="kit-heading" className="rounded-lg bg-paper p-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 id="kit-heading" className="text-lg font-bold">Ready-made messages</h2>
        <LangToggle lang={lang} />
      </div>
      <p className="mt-1 text-sm text-ink-soft">
        Built only from what&rsquo;s in the offer. Fill in the {hi ? "[भरें]" : "[fill in]"} parts before you send.
      </p>
      <div role="tablist" aria-label="Choose a message" className="mt-4 flex gap-1 border-b border-desk-deep">
        {(
          [
            ["complaint", "Cybercrime complaint"],
            ["reply", "Safe reply to the sender"],
          ] as const
        ).map(([id, label]) => (
          <button
            key={id}
            type="button"
            role="tab"
            aria-selected={open === id}
            onClick={() => setOpen(id)}
            className={`-mb-px border-b-[3px] px-3 py-2 text-sm font-semibold ${
              open === id ? "border-ink" : "border-transparent text-ink-soft hover:text-ink"
            }`}
          >
            {label}
          </button>
        ))}
      </div>
      <p className="mt-3 text-sm">
        {open === "complaint"
          ? "Paste this into the complaint form on cybercrime.gov.in, or read it out when you call 1930."
          : "Send this if you want to test the sender. A real recruiter can answer it, but a scammer usually goes quiet."}
      </p>
      <pre lang={lang} className="mt-3 max-h-80 overflow-auto whitespace-pre-wrap rounded-md bg-desk/40 p-4 font-letter text-sm leading-relaxed">
        {text}
      </pre>
      <div className="mt-3 flex flex-wrap items-center gap-3">
        <CopyButton text={text} label={open === "complaint" ? "Copy complaint" : "Copy reply"} />
        {open === "complaint" && (
          <a
            href="https://cybercrime.gov.in"
            target="_blank"
            rel="noreferrer"
            className="rounded-md bg-stamp px-3 py-1.5 text-sm font-semibold text-paper"
          >
            Open cybercrime.gov.in
          </a>
        )}
      </div>
    </section>
  );
}
