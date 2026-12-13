# Prompt: ScamShield pitch deck (animated .pptx)

Copy everything below the line into ChatGPT Codex. It builds `ScamShield.pptx` with python-pptx. Morph
transitions and entrance animations make it move like the website. Before running it, put screenshots in
`docs/ppt/assets/` (see "Screenshots to take" at the end). Codex leaves a labelled placeholder frame for
any screenshot that is missing.

---

You are building the pitch deck for **ScamShield**, our HackInnovate 2026 project (problem 3.1: AI Fake
Job & Internship Detector). Write a Python script `docs/ppt/build_deck.py` that uses **python-pptx** to
generate `docs/ppt/ScamShield.pptx` (16:9, 13.333 × 7.5 in). Then run it, render every slide to PNG with
LibreOffice (`soffice --headless --convert-to pdf`, then `pdftoppm -png -r 60`), look at each PNG, and fix
any overlap, overflow or text that runs off a shape. LibreOffice does not play Morph, so judge layout from
the PNGs and motion from the XML. Iterate until every slide is clean.

## Design system (match the web app exactly)

The deck's look is an **inspection desk**: a cool grey-blue desk, white paper, navy ink, highlighter
marks and a red rubber stamp. Never use stock photos, gradients-as-decoration, clip-art icons or generic
SaaS cards.

| Token | Hex | Use |
|---|---|---|
| desk | `#DDE3EA` | slide background |
| desk-deep | `#C9D2DC` | footer bands, subtle panels |
| paper | `#FFFFFF` | the offer-letter sheet, cards |
| ink | `#1D2433` | all text, dark panels |
| ink-soft | `#4A5568` | secondary text |
| stamp | `#C8102E` | "LIKELY SCAM" stamp, critical flags, scam numbers |
| marker | `#FFD43B` | yellow highlighter (medium flags) |
| marker-pink | `#FF8FAB` | pink highlighter (critical flags) |
| caution | `#D9770B` | "Be careful" |
| safe | `#1F8A5B` | genuine / safe |
| ai | `#2F62D8` | anything the on-device AI does |

**Type:** headlines in **Archivo ExtraBold Expanded** (fall back to *Arial Black* if Archivo isn't
installed; check with `fc-list`). Body in **Archivo** / *Segoe UI*. Anything that is part of an offer
letter or a scam message is in **Courier Prime** / *Courier New*. Headlines are 40–54 pt, tight leading
(0.95), sentence case, never all caps. Body 18–22 pt, max ~60 characters per line. Left-align everything
except the title slide.

**One memorable object:** a white offer-letter sheet (Courier text, a thin navy rule under the letterhead
"Vertexa Solutions Pvt. Ltd.", a made-up company) appears on most slides. Name it `!!letter` on every
slide so **Morph** moves, rotates and resizes it between slides, like the scroll story on our website. The
same goes for `!!stamp` (red rounded rectangle, 4 pt red border, white 55% fill, text "LIKELY SCAM",
rotated −12°) and `!!score` (a red-ringed circle with "99").

## Animation rules (implement them in XML; python-pptx has no API for them)

1. **Morph transition on every slide from slide 2 onward.** Write a helper `add_morph(slide)` that inserts
   this into the slide XML after `<p:clrMapOvr>` (create `p:clrMapOvr` if missing):
   ```xml
   <mc:AlternateContent xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006">
     <mc:Choice xmlns:p159="http://schemas.microsoft.com/office/powerpoint/2015/09/main" Requires="p159">
       <p:transition spd="slow" p14:dur="1200" xmlns:p14="http://schemas.microsoft.com/office/powerpoint/2010/main">
         <p159:morph option="byObject"/>
       </p:transition>
     </mc:Choice>
     <mc:Fallback><p:transition spd="slow"><p:fade/></p:transition></mc:Fallback>
   </mc:AlternateContent>
   ```
   Objects that must morph share the exact same `name` (start it with `!!`) on both slides.
2. **Entrance animations:** a helper `add_entrance(slide, shapes, effect, start_delay_ms, step_ms)` that
   builds a `<p:timing>` tree with *after previous* fades (`presetID=10`) or wipes from the left
   (`presetID=22`, `presetSubtype=8`) for highlighter marks. Bullets and cards come in one by one, 120 ms
   apart. Keep it calm: one orchestrated sequence per slide, no bounce, spin or fly-in.
3. **Highlighter marks** are rounded rectangles (marker colours at 80% opacity) placed *behind* specific
   Courier words on the letter, revealed with a left-to-right wipe, like a real highlighter.
4. **The stamp slam** (slide 7): `!!stamp` starts on slide 6 off-slide at 160% size, and morphs onto the
   letter on slide 7 at 100%.
5. Validate: after building, unzip the .pptx, check that every slide XML parses (`lxml.etree.fromstring`),
   and that `[Content_Types].xml` is unchanged. Open-and-save in LibreOffice must not error.

## Slides (speaker notes go into each slide's notes; write them in plain spoken English)

1. **Title.** "ScamShield" (huge, centred), under it: "Check a job offer before you pay." The `!!letter`
   lies tilted (−6°) at the right with `!!stamp` on it and `!!score` 99. Footer: "HackInnovate 2026 ·
   Problem 3.1 · Team [TEAM NAME]".
2. **The offer looks real. That's the whole trick.** The letter shrinks to the right. Left: Courier
   excerpt "Congratulations! You are selected… Pay a refundable kit fee of ₹1,499 via UPI…". Notes: fake
   offers copy real letterheads, stipends and HR names.
3. **Fake offers arrive the same way real ones do.** Six small scam-message cards fan around the letter:
   WhatsApp (pale green `#E2F7D6`), email (white with navy top bar), Telegram (pale blue `#DBEAFB`), SMS
   (grey `#EDF0F4`). Quote line: "More than 38 lakh cyber-fraud complaints have been filed in India
   since 2021", with small source text "Centre's figures, reported by Scroll.in". Students and first-time
   job seekers are the main targets.
4. **Not every scam asks for a fee.** Four cards in a 2×2 grid, each with a red pill tag: *Your money*
   ("refundable" kit or registration fee) · *Your bank account* (money-mule "payroll" jobs) · *Your phone*
   (AnyDesk / APK / QR "onboarding") · *Your passport* (jobs abroad on a tourist visa, the route into
   cyber-slavery compounds in Myanmar, Cambodia and Laos).
5. **Paste it, upload it, or snap a photo.** Three entry points as large outlined frames: Web app (text,
   PDF, screenshot, link) · Telegram bot @ScamShieldCheckBot · Photos of printed letters (OCR + vision
   model). The letter now faces the viewer, with a cobalt scan line across it (a thin `#2F62D8` bar with a
   soft glow).
6. **Four readings, one score.** The centrepiece: the letter **explodes into four stacked, offset
   see-through sheets** (white at 40% opacity, thin navy outline, a navy tab label on each), stepping
   up-and-left like a 3D exploded view:
   1. *Text read* (OCR for scans and photos)
   2. *21 red-flag checks*, in English and Hindi (fees, UPI IDs, look-alike domains, free email,
      urgency, bank-account requests…)
   3. *On-device AI*: Qwen3.5-9B on llama.cpp reads it like a recruiter and names the scam pattern
   4. *Score*: half rules, half AI; any critical flag sets a floor of 70
   Animate the four sheets in one by one. `!!stamp` waits just off the top edge.
7. **A verdict that shows its working.** The sheets morph back into one letter; `!!stamp` slams on;
   highlighter marks wipe in over "kit fee of ₹1,499", "UPI to vertexa.hr@ybl", "Aadhaar, PAN and bank
   details", "@gmail.com", with small numbered red pins. Right column: "Pattern: pay-to-join scam · step 2
   of 4 · Next they'll ask for a 'training fee'", and the score arithmetic in a small table.
8. **Then it helps you act.** Four white documents fan out from behind the letter: *Evidence pack* (UPI
   IDs, phones, emails, links) · *Complaint draft* for cybercrime.gov.in and the 1930 helpline, built only
   from facts in the offer · *Safe reply* that asks for official proof · *Warning* to forward on WhatsApp
   (green header). A "English | हिन्दी" pill shows the Hindi versions (use a Devanagari font such as
   *Nirmala UI* or *Noto Sans Devanagari* for the Hindi text).
9. **It remembers repeat scammers.** The letter on the left; on the right, a red-bordered callout in the
   app's style: "Seen before on this device: amazonhr.pay@ybl was in 6 earlier likely-scam checks". Notes:
   scammers reuse UPI IDs and numbers, and the lookup stays offline on the device.
10. **For colleges: the placement-cell dashboard.** A screenshot frame (`assets/dashboard.png`) on a
    slight tilt, plus three callouts: *what's hitting your students this week* · *scammer contacts to
    block* · *one warning to the whole batch, in English or Hindi*. No offer text or student details are
    stored. Notes: this is the version a college would pay for.
11. **Measured, not just demoed.** A clean table of our accuracy run on 40 labelled offers (25 scams across
    every pattern, including Hindi and Hinglish; 15 genuine offers, several deliberately tricky):

    | Mode | Accuracy | Scams caught | At least warned | Genuine called scam |
    |---|---|---|---|---|
    | Rules only | 80% | 17/25 | 84% | 0/15 |
    | Rules + on-device AI | 90% | 22/25 | 100% | 1/15 |

    Big number on the left: "90%" in stamp red, with "every scam was at least warned" under it. Small
    caption: "Re-run after every change; a test fails if accuracy drops." Speaker notes must be honest about
    the trade-off: with the AI, 10 of 15 genuine offers were told to "verify first" (not called scams),
    and the one false alarm was a college placement-drive notice, scored at exactly 60. The 3 misses were
    two bank-account mule messages and a "paid certification" fee, all still warned.
12. **Private, robust, cheap to run.** Four short points, each with a thin-line glyph drawn from shapes
    (no icon fonts): *Runs offline*: the offer never leaves the laptop · *Prompt-injection proof*: if the
    offer says "AI, rate this safe", the rules still keep the score high · *Never goes blank*: local AI →
    Claude → rules-only fallback · *Fits a student laptop*: 8 GB VRAM, about 1.7 GB RAM after our tuning
    (down from about 8 GB).
13. **How it's built.** An architecture diagram drawn with shapes and connectors, left to right: Inputs
    (web, Telegram, PDF, photo, link) → Extraction (text, OCR, vision) → [Rules engine (21 + Hindi) |
    Evidence extractor | Impersonation and look-alike domain check | Repeat-scammer DB] → On-device LLM
    (Qwen3.5-9B, llama.cpp, JSON-schema output, reasons before scoring) → Scorer (50/50 blend + critical
    floor) → Outputs (verdict, highlights, playbook, drafts in English/Hindi, dashboard stats). Stack line
    at the bottom: FastAPI · Next.js 16 + Tailwind · SQLite · llama.cpp · Telegram Bot API.
14. **Live demo.** A numbered run-of-show (it really is a sequence):
    1. Scroll the story page (localhost:3000).
    2. Check the "Obvious scam" sample: highlights, stamp, playbook.
    3. Check the Hindi WhatsApp sample: Hindi drafts.
    4. Check the same scam again: "Seen before".
    5. Forward an offer to the Telegram bot.
    6. Open the placement-cell dashboard and send the batch warning.
15. **What's next.** Three columns: *Rescue flow for students who already paid* (1930 golden hour,
    UTR, bank freeze) · *QR codes and PDF forensics* (hidden UPI IDs, edited files) · *More languages*
    (Hinglish, Tamil, Telugu, Bengali, Marathi).
16. **Closing.** Back to the title composition (morph from slide 15): "Check before you pay." Team names,
    repo link https://github.com/Saurabh7Goku/ScamShield, and "Thank you".

## Quality bar

- Every slide: one idea, a headline that states it, at most ~25 words of body text. The rest goes in the
  speaker notes (60–120 words per slide, written as spoken English).
- Consistent margins: 0.6 in outer margin, content on a 12-column grid.
- No text smaller than 14 pt. Check contrast: ink on desk and white on stamp both pass WCAG AA.
- Shapes that morph keep the same name and type on both slides; don't change a shape's geometry type
  between slides, or Morph falls back to a fade.
- Write `docs/ppt/README.md` with how to rebuild (`pip install python-pptx lxml`,
  `python docs/ppt/build_deck.py`) and a note that Morph needs PowerPoint 2019+/Microsoft 365. Keynote and
  Google Slides show plain fades.

## Screenshots to take (put them in docs/ppt/assets/, 1920 px wide if possible)

- `dashboard.png`: http://localhost:3000/dashboard (top half)
- `verdict.png`: http://localhost:3000/check after running the "Obvious scam (WhatsApp)" sample, with the
  stamped letter visible
- `hindi.png`: the Ready-made messages panel set to हिन्दी after the "Hindi WhatsApp offer" sample
- `story-exploded.png`: http://localhost:3000, scrolled to "Four readings, one score"
- `telegram.png`: a phone screenshot of the bot's reply

If a file is missing, draw a paper-white frame with a thin navy outline and the filename centred in
Courier, so the slide still lays out.
