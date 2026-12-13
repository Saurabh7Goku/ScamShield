"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import { ActionKit, ScammerDetails } from "@/components/ActionKit";
import { Explain } from "@/components/Explain";
import { InputPanel } from "@/components/InputPanel";
import { OfferSheet, type Pending } from "@/components/OfferSheet";
import { RecentChecks } from "@/components/RecentChecks";
import { NextSteps, Verdict } from "@/components/Verdict";
import { analyze, getHealth, getSamples, type AnalyzeInput } from "@/lib/api";
import { clearRecent, loadRecent, saveRecent, type RecentCheck } from "@/lib/history";
import type { Report, Sample } from "@/lib/types";

export default function Checker() {
  const [samples, setSamples] = useState<Sample[]>([]);
  const [report, setReport] = useState<Report | null>(null);
  const [preview, setPreview] = useState<Report | null>(null);
  const [pending, setPending] = useState<Pending | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [localModel, setLocalModel] = useState<boolean | null>(null);
  const [active, setActive] = useState<string | null>(null);
  const [recent, setRecent] = useState<RecentCheck[]>([]);
  const runId = useRef(0);
  const sheetRef = useRef<HTMLDivElement>(null);
  const loading = pending !== null && report === null && error === null;

  useEffect(() => {
    getSamples().then(setSamples).catch(() => setSamples([]));
    getHealth().then((h) => setLocalModel(h ? h.local_llm : null));
    queueMicrotask(() => setRecent(loadRecent())); // localStorage exists only in the browser
  }, []);

  async function run(input: AnalyzeInput) {
    const id = ++runId.current;
    const file = "file" in input ? input.file : null;
    const isImage = file?.type.startsWith("image/") ?? false;
    setReport(null);
    setPreview(null);
    setError(null);
    setActive(null);
    setPending({
      text: "text" in input ? input.text : undefined,
      imageUrl: isImage ? URL.createObjectURL(file!) : undefined,
      kind: "text" in input ? "text" : "url" in input ? "url" : isImage ? "image" : "pdf",
      startedAt: Date.now(),
    });
    if (window.innerWidth < 1024) sheetRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });

    // Rules answer in milliseconds: show their highlights while the AI is still reading.
    // (Images need the AI to read them first, so they skip the preview.)
    if (!isImage) {
      analyze(input, false)
        .then((r) => runId.current === id && setPreview((p) => p ?? r))
        .catch(() => {});
    }
    try {
      const r = await analyze(input, true);
      if (runId.current !== id) return;
      setReport(r);
      setRecent(saveRecent(r));
    } catch (e) {
      if (runId.current !== id) return;
      setError(e instanceof Error ? e.message : "Something went wrong. Try again.");
      setPending(null);
    }
  }

  function openRecent(c: RecentCheck) {
    runId.current++;
    setError(null);
    setActive(null);
    setPreview(null);
    setPending(null);
    setReport(c.report);
  }

  const showFlag = useCallback((id: string) => {
    setActive(id);
    document.querySelector(`[data-flag="${CSS.escape(id)}"]`)?.scrollIntoView({ behavior: "smooth", block: "center" });
  }, []);

  return (
    <div className="mx-auto max-w-7xl px-4 pb-16 pt-8 sm:px-8">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="display text-4xl sm:text-5xl">
            <Link href="/" className="hover:underline decoration-4 underline-offset-8" title="How ScamShield works">
              ScamShield
            </Link>
          </h1>
          <p className="mt-2 max-w-xl text-lg text-ink-soft">
            Got an internship or job offer? Check it here before you pay anything or share your Aadhaar.
          </p>
        </div>
        {localModel !== null && (
          <p className="flex items-center gap-2 rounded-full bg-paper px-3 py-1 text-sm">
            <span className={`h-2 w-2 rounded-full ${localModel ? "bg-safe" : "bg-caution"}`} aria-hidden="true" />
            {localModel ? "On-device AI ready" : "On-device AI offline, rules still work"}
          </p>
        )}
      </header>

      {/* Mobile: one column in reading order (input, sheet, verdict...). Desktop: two columns. */}
      <main className="mt-8 flex flex-col gap-6 lg:grid lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)] lg:items-start">
        <div className="contents lg:block lg:space-y-6">
          <div className="order-1">
            <InputPanel samples={samples} loading={loading} onSubmit={run} />
          </div>
          {error && (
            <p role="alert" className="order-2 rounded-lg border-l-4 border-stamp bg-paper p-4 font-semibold text-stamp">
              {error}
            </p>
          )}
          {report && (
            <div className="order-4">
              <Verdict key={`${report.text.length}-${report.score}`} report={report} onFlag={showFlag} />
            </div>
          )}
          {report && (
            <div className="order-6">
              <Explain report={report} />
            </div>
          )}
          {!pending && !report && (
            <div className="order-9">
              <RecentChecks
                items={recent}
                onOpen={openRecent}
                onClear={() => {
                  clearRecent();
                  setRecent([]);
                }}
              />
            </div>
          )}
        </div>

        <div className="contents lg:block lg:space-y-6">
          <div ref={sheetRef} className="order-3 scroll-mt-4">
            <OfferSheet report={report} preview={preview} pending={pending} active={active} onActivate={setActive} />
          </div>
          {report && (
            <>
              <div className="order-5">
                <NextSteps items={report.recommendations} />
              </div>
              <div className="order-7">
                <ScammerDetails report={report} />
              </div>
              <div className="order-8">
                <ActionKit report={report} />
              </div>
            </>
          )}
        </div>
      </main>

      <footer className="mt-12 rounded-lg bg-ink p-5 text-paper">
        <p className="text-lg font-semibold">Already paid or shared your details?</p>
        <p className="mt-1">
          Call the National Cyber Crime Helpline on <strong>1930</strong> right away, or file a complaint at{" "}
          <a href="https://cybercrime.gov.in" target="_blank" rel="noreferrer" className="underline underline-offset-4">
            cybercrime.gov.in
          </a>
          .
        </p>
      </footer>
    </div>
  );
}
