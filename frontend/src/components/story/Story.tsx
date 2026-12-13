"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { N, SCENES, TRACKS, poseAt, ramp, transformOf } from "./tracks";

/* ---------- The demo letter (a made-up company, so no real brand is shown as a scammer) ---------- */

type Seg = string | { t: string; i: number; kind: "critical" | "high" | "medium" };
const LETTER: Seg[][] = [
  ["Ref: VS/HR/2026/0417            12 Dec 2026"],
  ["Dear Candidate,"],
  [
    "Congratulations! You are selected as a Data Entry Intern (Work From Home). ",
    { t: "No interview required.", i: 0, kind: "medium" },
  ],
  ["Stipend: ₹38,000 a month for 3 hours a day."],
  [
    "To confirm your seat ",
    { t: "within 24 hours", i: 1, kind: "medium" },
    ":\n1. Pay a refundable ",
    { t: "kit fee of ₹1,499", i: 2, kind: "critical" },
    " via ",
    { t: "UPI to vertexa.hr@ybl", i: 3, kind: "critical" },
    "\n2. Send your ",
    { t: "Aadhaar, PAN and bank details", i: 4, kind: "critical" },
    " to ",
    { t: "vertexa.hrdesk@gmail.com", i: 5, kind: "high" },
  ],
  ["Questions? ", { t: "WhatsApp only", i: 6, kind: "medium" }, ": +91 98xxx xx021"],
  ["Regards,\nHR Team, Vertexa Solutions"],
];
const AI_FLAGGED = new Set([2, 3, 4, 5]);

function LetterText({ layer }: { layer: "text" | "marks" | "ai" }) {
  return (
    <div className={`st-text st-text-${layer}`}>
      {LETTER.map((para, pi) => (
        <p key={pi}>
          {para.map((seg, si) => {
            if (typeof seg === "string") return <span key={si}>{seg}</span>;
            if (layer === "text") return <span key={si}>{seg.t}</span>;
            if (layer === "marks")
              return (
                <span key={si} className={`st-mark st-mark-${seg.kind}`} style={{ "--i": seg.i } as React.CSSProperties}>
                  {seg.t}
                  <sup className={`st-pin st-pin-${seg.kind}`}>{seg.i + 1}</sup>
                </span>
              );
            return (
              <span key={si} className={AI_FLAGGED.has(seg.i) ? "st-ai-box" : undefined}>
                {seg.t}
              </span>
            );
          })}
        </p>
      ))}
    </div>
  );
}

/* ---------- Copy for each scene ---------- */

function Panel({ n, active, children }: { n: number; active: boolean; children: React.ReactNode }) {
  return (
    <section className="st-panel" data-active={active} aria-hidden={!active} aria-label={SCENES[n]}>
      {children}
    </section>
  );
}

const i = (n: number) => ({ "--i": n }) as React.CSSProperties;

export default function Story() {
  const section = useRef<HTMLDivElement>(null);
  const stage = useRef<HTMLDivElement>(null);
  const count = useRef<HTMLSpanElement>(null);
  const [scene, setScene] = useState(0);

  useEffect(() => {
    const sec = section.current;
    const st = stage.current;
    if (!sec || !st) return;
    const parts = Array.from(st.querySelectorAll<HTMLElement>("[data-track]")).map((el) => ({
      el,
      t: TRACKS[el.dataset.track ?? ""],
      world: el.dataset.track === "world",
    }));
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const finePointer = window.matchMedia("(pointer: fine)").matches;

    let target = 0;
    let cur = -1;
    let mx = 0, my = 0, tmx = 0, tmy = 0;
    let raf = 0;
    let shown = -1;

    const render = (p: number) => {
      for (const { el, t, world } of parts) {
        if (!t) continue;
        const pose = poseAt(t, p);
        el.style.transform = world ? transformOf(pose, my * -5, mx * 7, reduce ? 0.5 : 1) : transformOf(pose);
        el.style.opacity = String(pose.o);
        el.style.visibility = pose.o < 0.01 ? "hidden" : "visible";
      }
      st.style.setProperty("--scan", String(ramp(p, 2.35, 0.9)));
      st.style.setProperty("--marks", String(ramp(p, 3.2, 0.7)));
      st.style.setProperty("--ai", String(ramp(p, 3.55, 0.45)));
      st.style.setProperty("--pins", String(ramp(p, 4.45, 0.4)));
      if (count.current) count.current.textContent = String(Math.round(99 * ramp(p, 3.4, 0.6)));
      st.dataset.stamped = String(p > 4.6);
      const s = Math.round(p);
      if (s !== shown) {
        shown = s;
        st.dataset.scene = String(s);
        setScene(s);
      }
    };

    const frame = () => {
      raf = 0;
      const first = cur < 0;
      cur = reduce || first ? target : cur + (target - cur) * 0.11;
      if (Math.abs(target - cur) < 0.0004) cur = target;
      mx += (tmx - mx) * 0.07;
      my += (tmy - my) * 0.07;
      render(cur);
      if (cur !== target || Math.abs(tmx - mx) > 0.002 || Math.abs(tmy - my) > 0.002) raf = requestAnimationFrame(frame);
    };
    const kick = () => {
      if (!raf) raf = requestAnimationFrame(frame);
    };
    const read = () => {
      const per = (sec.offsetHeight - window.innerHeight) / (N - 1);
      target = Math.max(0, Math.min(N - 1, (window.scrollY - sec.offsetTop) / per));
      kick();
    };
    const point = (e: PointerEvent) => {
      tmx = (e.clientX / window.innerWidth) * 2 - 1;
      tmy = (e.clientY / window.innerHeight) * 2 - 1;
      kick();
    };

    read();
    window.addEventListener("scroll", read, { passive: true });
    window.addEventListener("resize", read);
    if (finePointer && !reduce) window.addEventListener("pointermove", point, { passive: true });
    return () => {
      cancelAnimationFrame(raf);
      window.removeEventListener("scroll", read);
      window.removeEventListener("resize", read);
      window.removeEventListener("pointermove", point);
    };
  }, []);

  const goTo = (n: number) => {
    const sec = section.current;
    if (!sec) return;
    const per = (sec.offsetHeight - window.innerHeight) / (N - 1);
    const smooth = !window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    window.scrollTo({ top: sec.offsetTop + n * per, behavior: smooth ? "smooth" : "auto" });
  };

  return (
    <div className="story">
      <header className="st-nav">
        <Link href="/" className="display text-xl tracking-tight" aria-label="ScamShield home">
          ScamShield
        </Link>
        <Link href="/check" className="st-cta st-cta-sm">
          Check an offer
        </Link>
      </header>

      <div ref={section} className="st-scroll" style={{ height: `${N * 100}vh` }}>
        {SCENES.map((name, n) => (
          <div key={name} className="st-snap" style={{ top: `${n * 100}vh` }} aria-hidden="true" />
        ))}

        <div className="st-sticky">
          {/* ---------------- 3D stage ---------------- */}
          <div ref={stage} className="st-stage" data-scene="0" data-stamped="false" aria-hidden="true">
            <div className="st-anchor">
              <div className="st-world" data-track="world">
                <div className="st-floor" />
                <div className="st-ring" data-track="ring">
                  <span>Everything stays on this laptop</span>
                </div>
                <div className="st-shadow" data-track="shadow" />

                {/* Scam messages */}
                <div className="st-card st-wa" data-track="c0">
                  <b className="st-tag">Pay to join</b>
                  <small>WhatsApp, unknown number</small>
                  Congrats!! Selected for WFH internship. Earn ₹2,500/day. Pay ₹1,499 registration today to confirm.
                </div>
                <div className="st-card st-mail" data-track="c1">
                  <b className="st-tag">Rent your account</b>
                  <small>careers.hr.desk@gmail.com</small>
                  <strong>Payroll assistant, start Monday</strong>
                  Receive client payments in your bank account and keep 10% as salary.
                </div>
                <div className="st-card st-tg" data-track="c2">
                  <b className="st-tag">Screen-share app</b>
                  <small>Telegram, &ldquo;HR Onboarding&rdquo;</small>
                  Install AnyDesk and send the 9-digit code so HR can set up your work laptop.
                </div>
                <div className="st-card st-doc" data-track="c3">
                  <b className="st-tag">Job abroad</b>
                  <small>Offer letter.pdf</small>
                  Data operator, Bangkok. ₹1.2 lakh a month. Travel on a tourist visa, work permit arranged later.
                </div>
                <div className="st-card st-sms" data-track="c4">
                  <small>SMS</small>
                  Part-time task job: like videos, earn ₹5,000 daily. Join our Telegram now.
                </div>
                <div className="st-card st-wa" data-track="c5">
                  <small>Telegram chat</small>
                  Interview done on chat. You are selected! Share PAN for your offer letter.
                </div>

                {/* What ScamShield hands back */}
                <div className="st-out" data-track="d0">
                  <h4>Evidence pack</h4>
                  <dl>
                    <dt>UPI ID</dt><dd>vertexa.hr@ybl</dd>
                    <dt>Phone</dt><dd>+91 98xxx xx021</dd>
                    <dt>Email</dt><dd>vertexa.hrdesk@gmail.com</dd>
                    <dt>Score</dt><dd>99 / 100</dd>
                  </dl>
                </div>
                <div className="st-out" data-track="d1">
                  <h4>Complaint draft</h4>
                  <p className="st-out-to">cybercrime.gov.in &middot; helpline 1930</p>
                  <p>Category: online job fraud. I received an offer from &ldquo;Vertexa Solutions&rdquo; asking for a ₹1,499 fee&hellip;</p>
                </div>
                <div className="st-out" data-track="d2">
                  <h4>Safe reply</h4>
                  <p>Thank you. Please send the offer from your official company email domain and I will review it with my college placement cell.</p>
                </div>
                <div className="st-out st-out-wa" data-track="d3">
                  <h4>Warn your friends</h4>
                  <p>Heads up: the &ldquo;Vertexa&rdquo; internship asks ₹1,499 upfront. ScamShield rated it 99/100 risk. Don&rsquo;t pay.</p>
                </div>

                {/* The letter, built from see-through layers */}
                <div className="st-letter" data-track="letter">
                  <div className="st-float">
                    <div className="st-layer st-paper">
                      <div className="st-head">
                        <span className="st-logo">V</span>
                        <span>
                          <b>Vertexa Solutions Pvt. Ltd.</b>
                          <i>Talent Acquisition</i>
                        </span>
                      </div>
                    </div>
                    <div className="st-layer st-sheet" data-track="l1">
                      <LetterText layer="text" />
                      <span className="st-tab">1 &nbsp;Text read</span>
                    </div>
                    <div className="st-layer st-sheet st-acetate" data-track="l2">
                      <LetterText layer="marks" />
                      <span className="st-tab">2 &nbsp;21 red-flag checks</span>
                    </div>
                    <div className="st-layer st-sheet st-acetate" data-track="l3">
                      <LetterText layer="ai" />
                      <span className="st-ai-note">AI: pay-to-join scam, identity theft risk</span>
                      <span className="st-tab">3 &nbsp;On-device AI</span>
                    </div>
                    <div className="st-layer st-sheet st-acetate" data-track="l4">
                      <div className="st-score">
                        <span ref={count}>0</span>
                        <small>risk</small>
                      </div>
                      <span className="st-tab">4 &nbsp;Score</span>
                    </div>
                    <div className="st-scanbeam" />
                    <div className="st-stamp">
                      Likely scam
                      <small>risk 99/100</small>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>

          {/* ---------------- Copy ---------------- */}
          <div className="st-copy">
            <Panel n={0} active={scene === 0}>
              <h1 className="st-h st-h-xl" style={i(0)}>The offer looks real. That&rsquo;s the whole trick.</h1>
              <p style={i(1)}>
                Fake internships copy real letterheads, real stipends and real HR names. This is how ScamShield spots them
                before a student pays a rupee.
              </p>
              <p className="st-hint" style={i(2)}>
                <span className="st-hint-line" /> Scroll to walk through it
              </p>
            </Panel>

            <Panel n={1} active={scene === 1}>
              <h2 className="st-h" style={i(0)}>Fake offers arrive the same way real ones do.</h2>
              <p style={i(1)}>
                WhatsApp forwards, Telegram groups, emails with a company logo. Students and first-time job seekers are
                the main targets: a first offer is exciting, and hard to question.
              </p>
              <p className="st-stat" style={i(2)}>
                More than 38 lakh cyber-fraud complaints have been filed in India since 2021.
                <small>Centre&rsquo;s figures, reported by Scroll.in</small>
              </p>
            </Panel>

            <Panel n={2} active={scene === 2}>
              <h2 className="st-h" style={i(0)}>Not every scam asks for a fee.</h2>
              <p style={i(1)}>The newer ones want something else you own.</p>
              <ul className="st-list" style={i(2)}>
                <li><b>Your money.</b> A &ldquo;refundable&rdquo; kit or registration fee.</li>
                <li><b>Your bank account.</b> Receive &ldquo;client payments&rdquo; and keep a cut.</li>
                <li><b>Your phone.</b> A screen-share app for &ldquo;onboarding&rdquo;.</li>
                <li><b>Your passport.</b> A job abroad on a tourist visa.</li>
              </ul>
            </Panel>

            <Panel n={3} active={scene === 3}>
              <h2 className="st-h" style={i(0)}>Paste it, upload it, or snap a photo.</h2>
              <p style={i(1)}>
                ScamShield reads chat messages, emails, PDFs and screenshots. Scanned letters go through OCR first, so a
                phone photo of a printout works too.
              </p>
            </Panel>

            <Panel n={4} active={scene === 4}>
              <h2 className="st-h" style={i(0)}>Four readings, one score.</h2>
              <ol className="st-steps" style={i(1)}>
                <li>Pulls the text out of the message, PDF or photo.</li>
                <li>Runs 21 red-flag checks: fees, UPI IDs, look-alike domains, free email, urgency, bank-account requests.</li>
                <li>An AI model on this laptop reads it like a recruiter would and names the scam pattern.</li>
                <li>Blends both into a score, half rules and half AI, with every point shown.</li>
              </ol>
            </Panel>

            <Panel n={5} active={scene === 5}>
              <h2 className="st-h" style={i(0)}>A verdict that shows its working.</h2>
              <p style={i(1)}>
                Every highlight is pinned to the reason it was flagged. A student sees which line gave the scam away, not
                just a red badge, and learns to spot the next one.
              </p>
            </Panel>

            <Panel n={6} active={scene === 6}>
              <h2 className="st-h" style={i(0)}>Then it helps you act.</h2>
              <ul className="st-list" style={i(1)}>
                <li><b>Evidence pack</b> with every UPI ID, phone number and email it found.</li>
                <li><b>Complaint draft</b> for cybercrime.gov.in and the 1930 helpline.</li>
                <li><b>Safe reply</b> that asks for official proof without giving anything away.</li>
                <li><b>Warning</b> to forward to friends on WhatsApp.</li>
              </ul>
              <p className="st-small" style={i(2)}>Also on Telegram: send any offer to @ScamShieldCheckBot.</p>
            </Panel>

            <Panel n={7} active={scene === 7}>
              <h2 className="st-h" style={i(0)}>And the offer never leaves this laptop.</h2>
              <p style={i(1)}>
                The rules and the AI model both run on the device. Nothing is uploaded to check an offer, so a letter full
                of personal details isn&rsquo;t shared a second time.
              </p>
              <div className="st-actions" style={i(2)}>
                <Link href="/check" className="st-cta">Check an offer</Link>
                <button type="button" className="st-link" onClick={() => goTo(0)}>Watch again</button>
              </div>
            </Panel>
          </div>

          {/* ---------------- Chapter rail ---------------- */}
          <nav className="st-rail" aria-label="Chapters">
            <span className="st-rail-fill" style={{ "--f": scene / (N - 1) } as React.CSSProperties} />
            {SCENES.map((name, n) => (
              <button
                key={name}
                type="button"
                onClick={() => goTo(n)}
                aria-current={scene === n ? "step" : undefined}
                aria-label={`Go to ${name}`}
              >
                <span className="st-rail-name">{name}</span>
                <span className="st-rail-dot" />
              </button>
            ))}
          </nav>
        </div>
      </div>

      <footer className="st-foot">
        <p>
          Built at HackInnovate 2026 for problem 3.1, the fake job and internship detector.{" "}
          <Link href="/check" className="underline underline-offset-4">Open the checker</Link>{" "}or the{" "}
          <Link href="/dashboard" className="underline underline-offset-4">placement cell dashboard</Link>.
        </p>
      </footer>
    </div>
  );
}
