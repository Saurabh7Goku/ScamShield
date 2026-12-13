# ScamShield: check a job offer before you pay anything

HackInnovate 2026 · Problem 3.1, AI Fake Job & Internship Detector

Students in India lose money to fake internships and job offers that ask for "registration fees", UPI deposits or Aadhaar details.
Paste the WhatsApp message, upload the offer letter (PDF) or a screenshot, or give a website link.
ScamShield returns three things:

- a **fraud risk score (0–100)**
- the **exact suspicious lines highlighted**, with a reason for each
- **what to do next**, including the 1930 helpline and cybercrime.gov.in

[Start all four services on Windows](#start-all-four-services-on-windows) · [Docker Compose](#alternative-run-all-four-with-docker-compose)

## How it works

```
input (text | pdf | image | url)
  └─ extract     → plain text (pypdf, vision model for scans/screenshots, httpx+bs4 for websites)
       ├─ rules  → 24 scored checks including payment demands, impersonation and repeat contacts
       └─ AI     → local Qwen3.5-9B on llama.cpp (GPU) → Claude fallback → rules-only fallback
            └─ scoring → 50% rules + 50% AI when available, otherwise rules alone. Critical rule hits set a minimum of 70.
```

- **Local AI option.** Set `LLM_PROVIDERS=local` for local inference. The default configuration can fall back to Claude when credentials are available. Website checks and Telegram require network access.
- **Independent rule checks.** A critical rule match keeps the score at 70 or above even if the AI rates an offer as safe.
- **Catches impersonation.** "Claims to be Amazon but mails from gmail.com", look-alike domains like `amaz0n-careers.in`, and fake government recruitment that isn't on a .gov.in site.
- **Helps you act, not just warn.** It pulls out the scammer's UPI IDs, phone numbers, emails and links, and gives you a ready-to-file cybercrime complaint built only from facts in the offer, plus a safe reply to test the sender.
- **Catches scams that never ask for money.** Bank-account "payment processing" jobs (money mules), APK / AnyDesk / QR phone takeovers, Aadhaar and selfie harvesting, chat-only interviews, and overseas "data entry" jobs on a tourist visa (the route into cyber-slavery compounds in Myanmar, Cambodia and Laos).
- **Explains every verdict.** It names the scam pattern, shows how that scam unfolds and which step this message is at, predicts what the scammer will ask for next, lists the AI's reasoning steps and what makes the offer look convincing, and shows the score arithmetic point by point. The AI is given ScamShield's verified facts (official domains, matched rules, today's date) so it reasons from evidence instead of guessing.
- **Speaks Hindi.** Offers written in Hindi are checked by the same red-flag rules, and the complaint, safe reply and WhatsApp warning come in Hindi automatically (switch with English / हिन्दी in the web app, or /hindi and /english in Telegram).
- **Repeat contacts.** ScamShield checks phone numbers, UPI IDs and emails against previous high-risk reports on the same database. A match alone adds 35 points. Another high or critical rule makes the match critical.
- **Placement cell dashboard** (`/dashboard`). It shows which scams are reaching students: checks per day by verdict, scam patterns, top red flags, impersonated companies, and scammer contacts to block. It also writes one warning, in English or Hindi, to send to the whole batch. The database stores check statistics and contact identifiers from risky offers, but no full offer text. For a demo with an empty database, `python -m app.stats --demo` adds clearly-marked demo checks, and `--clear-demo` removes them.
- **Measured accuracy.** `python -m eval.run` (rules only, about a second) and `python -m eval.run --ai` (full pipeline) score ScamShield on 40 labelled offers in `backend/eval/cases.jsonl`. The results show on the dashboard. A test fails if rules-only accuracy drops below the recorded baseline.
- **Works in Telegram too.** Forward a suspicious message to the bot and get the verdict in the chat.
- **Rules-only fallback.** Text and text-based PDFs still work if both AI providers are unavailable. Image and scanned PDF extraction needs a vision model.

## Start all four services on Windows

Use **four PowerShell terminals**, one per service. Start each terminal in the repository root, the folder containing `docker-compose.yml`. On this machine, run `Set-Location C:\Saurabh\hackathon` in each new terminal. Leave each service running while you start the next.

| Terminal | Service | Ready when |
| --- | --- | --- |
| 1 | Local AI model (llama.cpp) | [Model health](http://127.0.0.1:8080/health) returns `{"status":"ok"}` |
| 2 | Backend API (FastAPI) | [API health](http://127.0.0.1:8000/api/health) shows `"api":"ok"` and `"local_llm":true` |
| 3 | Web app (Next.js) | The [offer checker](http://localhost:3000/check) opens |
| 4 | Telegram bot | The bot replies to `/start` in Telegram |

The web app calls the API. The bot runs the same analysis code directly and connects to Telegram by long polling. Both use the local model and share `backend/data/scamshield.db` when run from this checkout. SQLite starts automatically.

### One-time setup

Skip to [Terminal 1](#terminal-1-start-the-local-ai-model) if the dependencies, model files and bot token are already in place.

Install Python 3.11+ and Node.js 20.9+ with npm. The bundled Windows model setup targets NVIDIA RTX 40/50 series GPUs with a compatible CUDA 13.5 driver. The default model configuration uses about 7.2 GB of VRAM. See [Running without the GPU](#running-without-the-gpu) for other options.

Run these commands once from the repository root. The API and bot share the same Python environment.

```powershell
python --version
node --version
npm.cmd --version

python -m venv .\backend\.venv
.\backend\.venv\Scripts\python.exe -m pip install -r .\backend\requirements.txt
npm.cmd --prefix .\frontend ci

# Downloads llama.cpp and about 6.6 GB of model weights
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\llm\setup-llm.ps1
```

To set up Telegram, open **@BotFather** in Telegram, send `/newbot`, follow the prompts and copy the token. If you already have a bot, use its existing token. The following commands preserve any existing settings.

```powershell
if (-not (Test-Path .\backend\.env)) {
    Copy-Item .\backend\.env.example .\backend\.env
}
notepad.exe .\backend\.env
```

In that file, set `TELEGRAM_BOT_TOKEN=your_actual_token`, save it and close the editor. Keep this file private. Git ignores it. The bot reads it on startup and gives priority to variables already set in its terminal.

### Terminal 1. Start the local AI model

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\llm\start-llm.ps1
```

Wait for [model health](http://127.0.0.1:8080/health) to return `ok`. If the GPU runs out of memory, stop the server with **Ctrl+C** and run the same command with `-LowVram` at the end. This moves image processing to the CPU.

### Terminal 2. Start the backend API

```powershell
Set-Location .\backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Open [API health](http://127.0.0.1:8000/api/health) or [interactive API docs](http://127.0.0.1:8000/docs). If `local_llm` is `false`, check Terminal 1. The API can still process text and PDFs with selectable text using rules alone.

### Terminal 3. Start the web app

```powershell
Set-Location .\frontend
npm.cmd run dev -- --port 3000
```

Open the [home page](http://localhost:3000), [offer checker](http://localhost:3000/check) or [placement cell dashboard](http://localhost:3000/dashboard). These pages all run on the same service. Keep port 3000 free because the API allows this browser origin by default.

### Terminal 4. Start the Telegram bot

```powershell
Set-Location .\backend
.\.venv\Scripts\python.exe -m bot.telegram_bot
```

Wait for `ScamShield bot running as @...`. Open that username in Telegram and send `/start`, then forward a message, PDF or screenshot. Try `/reply` or `/complaint` after the first check. Run only one polling process per token. The bot needs internet access but no public URL or inbound port.

### Verify the setup and stop the services

From a spare PowerShell terminal, check both servers.

```powershell
Invoke-RestMethod http://127.0.0.1:8080/health
Invoke-RestMethod http://127.0.0.1:8000/api/health
```

Upload `backend/samples/offer-tests/01-Kitevale.pdf` in the checker and send `03-Fernridge.png` from the same folder to the bot. Expect a high-risk PDF and a low-risk image. Refresh the dashboard to see the completed checks. Image and scanned PDF checks need a working vision model.

To shut down, press **Ctrl+C** in each terminal, starting with the bot and ending with the model. For later runs, repeat just the four terminal sections from the repository root.

### Running without the GPU

Skip the model download and Terminal 1. Set one of the following options in **both** the API and bot terminals before starting them.

- **Rules only** — run `$env:LLM_PROVIDERS = "rules"`. This skips both configured AI providers. Use text or text-based PDFs.
- **Claude only** — run `$env:LLM_PROVIDERS = "claude"` and supply `ANTHROPIC_API_KEY` in each terminal. This sends submitted content to the external provider.

The default provider order is `local,claude`. To keep AI analysis local, set `$env:LLM_PROVIDERS = "local"` in both terminals. The bot loads `backend/.env` automatically. The API command above reads variables from PowerShell. Restart a service after changing its environment.

### Run backend tests

From the repository root in a separate terminal, run the test suite without starting any services.

```powershell
Set-Location .\backend
.\.venv\Scripts\python.exe -m pytest -q
```

## Alternative: run all four with Docker Compose

Use Docker Desktop with WSL2 and NVIDIA GPU support. Stop any native services using the same ports or Telegram token. Run the model setup once so the two GGUF files listed under [Model](#model) exist in `llm/models`. Prepare `backend/.env` as described above.

From the repository root, start all four containers and check their status.

```powershell
docker compose --env-file .\backend\.env --profile bot up --build -d
docker compose --env-file .\backend\.env --profile bot ps
docker compose --env-file .\backend\.env --profile bot logs -f llm api web bot
```

Press **Ctrl+C** to stop following the logs. The containers keep running. Use the same health links and Telegram check as above. Omit `--profile bot` to run only the model, API and website. The current Compose file gives the API and bot separate container databases, so the dashboard only sees API checks. Removing the containers also removes their local history.

Use this command to stop and remove the containers.

```powershell
docker compose --env-file .\backend\.env --profile bot down
```

## Model

The model is `unsloth/Qwen3.5-9B-GGUF`. The weights file is `Qwen3.5-9B-Q4_K_M.gguf` (5.7 GB), plus `mmproj-F16.gguf` (0.9 GB) for reading screenshots.
It uses about 7.2 GB of VRAM and about 1.7 GB of system RAM with an 8K context. Measured on an RTX 5050 Laptop GPU (8 GB) with 24 GB RAM: 7–16 seconds per text check, about 17 seconds for a photo of a letter.

Memory tuning (see the comments in `llm/start-llm.ps1`):
- `--load-mode none` stops Windows keeping a 4–5 GB memory-mapped copy of the model in RAM while it runs on the GPU. This alone cut llama-server's RAM use from about 8 GB to 1.7 GB, with no change in speed.
- `--cache-ram 512` caps llama.cpp's prompt cache in RAM, which defaults to 8 GB.
- Need VRAM for something else? Run `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\llm\start-llm.ps1 -LowVram` to move the vision encoder to system RAM. That frees about 1.4 GB of VRAM, but photo checks take about 47 seconds instead of 9.

## Report fraud

Call **1930** (National Cyber Crime Helpline) or file a report at **cybercrime.gov.in**.
