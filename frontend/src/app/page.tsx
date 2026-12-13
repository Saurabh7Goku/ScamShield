"use client";

import { useEffect, useState } from "react";
import { ActionKit, ScammerDetails } from "@/components/ActionKit";
import { InputPanel } from "@/components/InputPanel";
import { Explain } from "@/components/Explain";
import { OfferSheet } from "@/components/OfferSheet";
import { NextSteps, Verdict } from "@/components/Verdict";
import { analyze, getHealth, getSamples, type AnalyzeInput } from "@/lib/api";
import type { Report, Sample } from "@/lib/types";

export default function Home() {
  const [samples, setSamples] = useState<Sample[]>([]);
  const [report, setReport] = useState<Report | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [localModel, setLocalModel] = useState<boolean | null>(null);

  useEffect(() => {
    getSamples().then(setSamples).catch(() => setSamples([]));
    getHealth().then((h) => setLocalModel(h ? h.local_llm : null));
  }, []);

  async function run(input: AnalyzeInput) {
    setLoading(true);
    setError(null);
    try {
      setReport(await analyze(input));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Something went wrong. Try again.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="mx-auto max-w-7xl px-4 pb-16 pt-8 sm:px-8">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="display text-4xl sm:text-5xl">ScamShield</h1>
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

      <main className="mt-8 grid gap-6 lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)] lg:items-start">
        <div className="space-y-6">
          <InputPanel samples={samples} loading={loading} onSubmit={run} />
          {error && (
            <p role="alert" className="rounded-lg border-l-4 border-stamp bg-paper p-4 font-semibold text-stamp">
              {error}
            </p>
          )}
          {report && !loading && <Verdict report={report} />}
          {report && !loading && <Explain report={report} />}
        </div>

        <div className="space-y-6 lg:sticky lg:top-6">
          <OfferSheet report={report} loading={loading} />
          {report && !loading && (
            <>
              <NextSteps items={report.recommendations} />
              <ScammerDetails report={report} />
              <ActionKit report={report} />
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
