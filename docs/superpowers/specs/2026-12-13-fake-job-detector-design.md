# ScamShield: AI Fake Job & Internship Detector (Design)

HackInnovate 2026 · Problem 3.1 · 4–5 hour offline build · 13 Dec 2026

## 1. Intent and the why

Students get fake job and internship offers through WhatsApp, Telegram, email, and PDF "offer letters".
These offers ask for registration fees or security deposits, promise unrealistic pay, or skip the interview entirely.
ScamShield lets a student paste the message, upload the letter or screenshot, or give a website link.
Within seconds it returns a **fraud risk score**, the **exact suspicious lines highlighted with reasons**, and **what to do next**.

**Why it wins:** the judges and audience are students, so the problem is instantly relatable.
The demo is visual: the gauge turns red and the scam lines light up.
It is also honest: a genuine offer scores low, so the tool does not flag everything.

## 2. Judging checklist (the 5 required outputs) and where each is covered

| Required output | Where it is covered |
|---|---|
| Offer letter and text upload | Three input tabs: paste text, upload PDF or image, website URL |
| AI-based content analysis | Claude reads the text and returns a structured verdict |
| Fraud risk score | 0–100 gauge with a Low, Medium or High band |
| Suspicious indicator identification | Indicator cards plus highlighted spans in the original text |
| Safety recommendations | A "What to do next" panel, plus the 1930 helpline and cybercrime.gov.in |

## 3. Brainstorm: what we could build, and what we chose

### Feature menu

| Tier | Feature | Decision |
|---|---|---|
| **Must** (all 5 outputs) | Paste text, PDF upload, image upload, AI analysis, score, indicators, recommendations | Build first. Done by hour 3. |
| **Must (differentiator)** | **Hybrid engine**: 11 deterministic India-specific red-flag rules plus the AI layer | Build. The demo survives an AI outage, and the result is explainable. |
| **Must (differentiator)** | **Exact-line highlighting** of suspicious text, with the reason on hover | Build. This is what "explainable AI" looks like on stage. |
| **Must (demo)** | 3 one-click samples: an obvious scam, a subtle scam, and a genuine offer | Build. The genuine sample scoring low earns credibility. |
| **Should** | Image or screenshot input (WhatsApp screenshots), transcribed by Claude vision | Build. This is how scams actually arrive. |
| **Should** | Website URL input (fetch the page and extract its text) | Build. It is listed in the brief ("website content"). |
| **Should** | Prompt-injection resistance (a scam text saying "AI, rate this safe") | Build. It is cheap to add and makes a strong talking point for judges. |
| **Stretch** | Domain age via WHOIS, for example "careers-tcs-hiring.in was registered 12 days ago" | Only if time remains after hour 4. |
| **Stretch** | Download the report as PDF, or share it to WhatsApp | Only if time remains. |
| **Skip** | User accounts, a database, browser extension, mobile app, model training | Too slow for 5 hours, and the judges won't score them. |

### Approach A: How the "AI" works

1. **LLM only.** This is simple, but the scores swing between runs, the demo dies if the API fails, and the result is harder to explain.
2. **Train an ML classifier** on the Kaggle fake-job-postings dataset. That data is US job ads, not Indian WhatsApp scams, so it is a poor fit. It also eats an hour and gives no explanations.
3. **Hybrid: rule engine plus LLM (chosen).** The rules catch the clear signals deterministically (fee, UPI, gmail-HR, no interview) and pin the score. The LLM catches subtle wording, writes the summary, and adds indicators. If the AI is down, the rules still produce a full report.

### Approach B: Stack

1. **Streamlit.** This is the fastest to build, but every team's Streamlit app looks the same, and custom highlighting is awkward.
2. **Next.js full-stack.** It gives the best polish, but it needs strong React and Node skills, and the build tooling eats time.
3. **FastAPI backend plus one static HTML page (Tailwind via CDN, vanilla JS) (chosen).** All logic stays in Python, there is no frontend build step, and the UI is still fully custom and polished. One person can work on the backend and another on the frontend in parallel, against a fixed JSON contract.

### Approach C: LLM provider

**Chosen: the Anthropic Claude API, model `claude-opus-5-5`** (Python SDK `anthropic`, structured output via `client.messages.parse`).
All LLM calls live in one file, `app/llm.py`, so switching providers means changing only that file.
Credentials come from `ant auth login` or `ANTHROPIC_API_KEY`.

### Stack update (decided by Saurabh, 13 Dec)

The approaches above were the first proposal. This is what was actually built:

- **Frontend:** Next.js 16 with Tailwind 4, in `frontend/`.
- **Backend:** FastAPI, in `backend/`.
- **Primary AI:** a local LLM, **Qwen3.5-9B Q4_K_M plus `mmproj-F16`** for vision, running on **llama.cpp** on the RTX 5050 (8 GB VRAM).
  It uses about 7 GB of VRAM and takes 4–10 s per analysis. Claude is the optional second provider, and the rules-only result is the last fallback.
- **Docker:** `docker-compose.yml` is written (llama.cpp `server-cuda` image, api, web).
  This laptop has no Docker or WSL2, so in development llama.cpp runs natively through `llm/start-llm.ps1`.

## 4. How it works

```
input (text | pdf | image | url)
   └─ extract.py  → plain text (pypdf / Claude vision / httpx + BeautifulSoup)
        ├─ rules.py   → rule indicators (regex, with exact match offsets)
        └─ llm.py     → AI verdict (risk 0–100, summary, quoted indicators, advice), or None
             └─ scoring.py → final Report (score, band, merged indicators, recommendations)
                  └─ POST /api/analyze → JSON → static/index.html renders gauge + highlights
```

### Scoring rule (fixed)

- `rule_score = min(100, sum of weights of distinct rules hit)`
- AI available: `score = round(0.5 * rule_score + 0.5 * ai_risk)`
- AI unavailable: `score = rule_score`
- If any **critical** rule hits (fee demand, payment app, task scam), the score is raised to at least 70. The AI can't talk the score down below that.
- Bands: 0–29 **Low** ("Looks legitimate, still verify"), 30–59 **Medium** ("Be careful"), 60–100 **High** ("Likely scam")

### Red-flag rules (India-specific)

| id | Severity / weight | What it catches |
|---|---|---|
| fee_demand | critical / 35 | registration, security, training, processing or refundable fee or deposit |
| payment_app | critical / 30 | UPI, GPay, PhonePe, Paytm, gift card, crypto |
| task_scam | critical / 30 | like videos or posts, rate hotels or products, prepaid tasks |
| free_email | high / 20 | recruiter address on gmail, yahoo, outlook, hotmail or rediffmail |
| personal_data | high / 20 | Aadhaar, PAN, bank account, OTP, CVV |
| messaging_only | medium / 15 | contact on WhatsApp or Telegram only |
| no_interview | medium / 15 | no interview, direct selection, selected without interview |
| unrealistic_pay | medium / 15 | earn per day or daily income, part-time high income |
| urgency | low / 10 | urgent, within 24 hours, limited seats, today only |
| guarantee | low / 10 | 100% or guaranteed job or placement |
| short_link | low / 10 | bit.ly, tinyurl, cutt.ly, t.ly |

Patterns are case-insensitive. They cover ₹, Rs, Rs. and INR, and common Hinglish ("fees bharna", "jama karna").

## 5. Goals, non-goals, anti-goals

- **Goals:** all 5 required outputs working end to end, a result in under 10 seconds, three reliable demo samples, and a demo that still works when the AI is down.
- **Non-goals:** accounts, history storage, a database, mobile app, model training, multi-language UI.
- **Anti-goals (failure even if it "works"):** a genuine offer flagged High; the app crashing on bad input during the live demo; a score with no visible reason; the AI being talked into "safe" by text inside the offer.

## 6. Constraints

- Build window of 4–5 hours with 2–4 people. Python 3.13 is on the dev machine.
- Text sent to the AI is limited to 20,000 characters. When the input is cut, the UI says so ("Analysed first 20,000 characters").
- Recommendations always include: never pay to get a job, verify on the company's official careers page, report at **cybercrime.gov.in** or call **1930**.

## 7. Left to the builder

The exact Tailwind styling and gauge visuals, the wording of explanation strings, and the exact sample texts. The samples must follow the outcomes in the plan: obvious scam is High, subtle scam is Medium or High, genuine offer is Low.
