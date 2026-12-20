# AI Personal Agent & Automation System (Personal AI OS V2)

> A self-hosted, multi-agent Personal AI Executive Assistant powered by n8n, a 4-Provider ₹0 Multi-Model Router (Groq, Google Gemini, OpenRouter Free, NVIDIA NIM), Supabase, PostgreSQL, Hermes Agent, and OpenClaw — controlled from a single CEO-locked Slack interface (Desktop & Mobile).

![Status](https://img.shields.io/badge/status-active-brightgreen)
![Self-hosted](https://img.shields.io/badge/deployment-self--hosted-blue)
![Architecture](https://img.shields.io/badge/architecture-hybrid%20sub--workflows-purple)

## Overview

This system turns **Slack** (Desktop and Mobile) into a unified remote control for your productivity, intelligence briefings, cloud memory, and local Windows PC automation.

Incoming requests in Slack route through a **Cloudflare Tunnel** to a self-hosted **n8n V2** instance running in Docker. The **Hybrid Main AI Agent** (Google Gemini 2.5 Flash) delegates specialized actions to modular domain sub-workflows, persists conversation memory in **PostgreSQL**, stores long-term knowledge and cross-agent shared context in **Supabase**, and delegates local Windows PC tasks to **Hermes Agent / OpenClaw** via a local HTTP bridge.

---

## Capabilities

### 1. Unified CEO-Locked Slack Boss Agent (`#personal-agent-v2`)
- Natural-language chat from Slack Desktop or Mobile with bot-loop prevention, `Asia/Kolkata` timezone-aware date/time handling (`runtime_now`), and **strict Slack User-ID lock (`U0BL2MJDCKA`)** so only Harshil can command the agent.
- **4-Provider ₹0 Multi-Model Free Router (`paV2ModelRouter14`):** Automatically routes across **Groq (`openai/gpt-oss-20b` fast / `openai/gpt-oss-120b` deep)** → **Google Gemini 2.5 Flash / Flash-Lite** → **OpenRouter Free (`openrouter/free`)** → **NVIDIA NIM (`nemotron-3.5-lightning`)**.
- **Google Calendar:** Create, list, find, update, and delete events with conflict checking.
- **Gmail:** Search, read, summarize, create safe drafts, and send confirmed emails.
- **Hero Skill Email Assistant (`paV2HeroEmail011` + `skills/email-playbook.md`):** Runs every 3 hours (or on demand from Slack), classifies unread non-promo emails (`sponsor_collab`, `client_job`, `urgent_action`, `ignore`, `ask_ceo`), drafts replies without auto-sending, and posts approval cards to Slack.
- **True Phone Voice-Note Second Brain (`paV2VoiceBrain12`):** Record a voice note using the Slack mobile mic button in `#personal-agent-v2` → auto-transcribed via **Groq Whisper (`whisper-large-v3-turbo`)** with **Gemini 2.5 Flash Audio** fallback → extracts Summary, Decisions & Action Items → saves memory in Supabase (`voice-second-brain`) and creates Tasks.
- **Expense Tracking (Google Sheets):** Retrieve, add, and update expenses using exact row IDs.
- **Notes (Google Docs):** Create, read, and append/update notes without accidental overwrites.
- **Task Management (Google Tasks):** Create, list, update, complete, and delete tasks with due dates.
- **Web Search & Math:** Live web search via SerpAPI and exact arithmetic via Calculator.
- **Google Drive & Notion:** Search Drive files/folders and query/update Notion via dedicated sub-workflows.

### 2. Daily AI & Tech News Briefing (AI/Tech Only · 4-Day Catch-Up Safe)
- Strictly **AI, Technology, Software, Dev Tools, Hardware & Tech Startups** (no geopolitics or general finance noise).
- Aggregates live feeds via `this.helpers.httpRequest` from **Google News AI/Tech/Dev, TechCrunch AI, The Verge AI, Ars Technica, MIT Tech Review, Hugging Face, Reddit (`r/LocalLLaMA`, `r/artificial`, `r/MachineLearning`, `r/technology`), Hacker News, YouTube, and Medium**.
- Structured into **🔥 Top News**, **⚡ Medium News**, and **📌 Small News** from all mediums (single-asterisk Slack formatting, no `**` clutter).
- **4-Day Catch-Up Gate:** Checks `daily_briefings` sorted by newest date and automatically delivers any missed days (up to the last **4 days**) whenever Docker turns back on.

### 3. YouTube Full-Video Analyst & Cloud Knowledge Base
- Paste any YouTube URL in Slack to extract transcript/metadata, generate an executive brief + key takeaways, and archive it permanently in Supabase (`knowledge_items`).
- Save and recall long-term personal preferences, facts, and rules in Supabase (`clone_memory`).

### 4. Local PC Operator & Cross-Agent Shared Memory
- **Hermes Agent & OpenClaw Integration:** Local Windows PC tasks are delegated via `tools/hermes_pc_bridge.py` (`http://host.docker.internal:8787`, auto-started silently on Windows login via `HermesPCBridge.vbs`).
- **Safe PC Operator Actions (`paV2PcOperator13`):**
  - `status`, `list_projects`, `open_url`, `sync_videos_ai`, `openbot_task`, `run_backup`
  - `list_files` & `read_file` — inspect/read files inside **ONLY** `C:\Users\Harshil\Projects`, `C:\Users\Harshil\Videos AI`, and `C:\Users\Harshil\Downloads` (`Documents` and system folders are hard-blocked).
  - `send_file_to_slack` — uploads existing files (PDF, PNG, EPUB, DOCX, etc., up to 20 MB) directly to `#personal-agent-v2` for phone download (scans text/code files and blocks raw secrets).
  - `save_and_send_report` — compiles combined web + local file analysis into a clean `.pdf` (ReportLab) or `.md` report inside `C:\Users\Harshil\Downloads\Agent-Reports\` (never overwrites existing files) and uploads it straight to your phone in Slack.
- **Shared Context (`shared_context`):** Cross-channel/cross-agent memory in Supabase so n8n, Hermes Agent, Content OS, Book OS, and OpenClaw share context.

### 5. Security, Anti-Leak Guardrails, Backups & Error Monitoring
- **Strict Secret Redaction & Upload Scanner:** Automatically scrubs API keys, tokens, JWTs, and private keys (`[REDACTED_SECRET]`) in all PC bridge outputs and blocks uploading files containing raw credentials or `.env`/key/sqlite filenames.
- **Read-Only Default & Mandatory CEO Permission:** Modifying, overwriting, renaming, or deleting local files, sending external emails, or running destructive commands is hard-blocked (`403`) until Harshil explicitly confirms in Slack.
- **Weekly Automated Disaster-Recovery Backup (`paV2WeeklyBackup15` + `tools/weekly_backup.py`):** Every **Sunday at 3:00 AM IST** (and on demand via webhook `run-weekly-backup`), archives all live n8n workflows, SQLite DB snapshot, `skills/`, `tools/`, `workflow-exports/`, `Book/engine/`, and `Videos AI` docs into gitignored `backups/` (rotating to keep the latest 4 snapshots).
- **Global Error & OAuth Monitor (`paV2ErrorMon0009`):** Logs workflow/credential failures to Supabase (`action_audit_log`) and sends instant alerts to Slack.

### 6. Content OS — `Videos AI` Growth & Analytics Engine
- Companion repository: **[Content-OS](https://github.com/harshil1876/Content-OS)** · Live Dashboard: `https://content-os-dashboard.vercel.app`
- **Multi-Platform Live Sync (`cosEodScan000001`):** Pulls real **YouTube Data API v3 + YouTube Analytics API** (Shorts vs. Long-Form, Views, AVD, **Long-Form Watch Hours Only**, **Paid Promotions vs Organic**, Subscribers), **Instagram Graph API v22.0** (Views, Reach, Watch Time, Followers), and **X CSV Imports** (`cosXImport000002`) into Notion with permanent per-video upsert (zero duplicate rows).
- **Weekly Sunday Engine Cadence (1x/week, starting Jan 3, 2027):** Background/manual syncs run silently without spamming daily Slack reports. Once every Sunday, the engine evaluates videos (`>= 48h` old), accounts for Paid Promotions vs Organic, and proposes 1–2 structured CEO-approval Engine Updates (**Pattern / Evidence / Action / Target Metric** — no raw UUIDs).
- **Segregated Pipeline + Auto-Publish Sync:** Automatically moves matching ideas to **Published** and adds live published YouTube videos when Sync runs, segregated across **In Production**, **Ideas Backlog**, **Published**, and **Skipped**.
- **Competitor vs `channel-strategy.md` Scorecard:** Compares cached Apify competitors & vidIQ outliers directly against all 6 pillars of `channel-strategy.md` (0 extra credits, never auto-inserts into Pipeline).
- **Slack `#content-os` Assistant (`cosSlackAgent004`):** Ask for platform totals, request 8-point audits, trigger `sync now`, or run `approve <id>` / `reject <id>` from Slack Desktop or Mobile.
- **CEO-Governed Local Sync (`cosApprovedSync3` + `tools/videos_ai_sync.py`):** Append-only syncing into `Videos AI` with timestamped backups.

### 7. Book OS — Amazon KDP Publishing House & AI Studio
- Companion repository: **[Book-OS](https://github.com/harshil1876/Book-OS)** · Live Dashboard: `https://book-os-dashboard-chi.vercel.app`
- **Shared Cloud Brain:** Uses the same **Supabase (`personal-ai-os`)**, **Notion (`Book OS — KDP Publishing Tracker`)**, and **4-Provider ₹0 Multi-Model Router** (`Groq → Gemini → OpenRouter Free → NVIDIA NIM`).
- **Live Market & Publishing Engine:** Combines the free **Google Books API**, Apify research, CEO Strategy Debate, full-book drafting, Recharts royalty/stage analytics, and 1-click local KDP packaging (`POST /build-book` via Hermes PC Bridge + `engine/kdp_engine.py`) outputting `*-ebook.epub`, `*-paperback-6x9.pdf`, `*-cover-1600x2560.png`, and `*-kdp-upload-sheet.md` into `Book/books/<Book Title>/dist/`.

---

## Architecture

```text
Slack (Desktop & Mobile) ──► Cloudflare Tunnel (hooks.personalaios.app) ──► n8n V2 (Docker :5679)
                                                                                 │
                 ┌───────────────────────────────────────────────────────────────┤
                 ▼                                                               ▼
   Personal Agent V2 - Hybrid Main                                Daily 8AM Intelligence Briefing
   (Gemini 2.5 Flash + Postgres Memory)                           (30-min Catch-Up Gate + Feeds + Gmail)
         ├── Calendar Sub-workflow                                               │
         ├── Email Sub-workflow                                                  ▼
         ├── Expense Sub-workflow                                       Supabase Cloud Brain
         ├── Notes Sub-workflow                                   (daily_briefings, knowledge_items,
         ├── Tasks Sub-workflow                                    clone_memory, shared_context,
         ├── YouTube & Knowledge Sub-workflow ───────────────────► action_audit_log)
         ├── Drive Sub-workflow
         ├── Hermes PC Sub-workflow ──► Local PC Bridge (:8787) ──► Hermes Agent / OpenClaw
         ├── Google Search (SerpAPI) & Calculator
         └── Error & OAuth Monitor ──► Slack Alerts + Audit Log
```

---

## Tech Stack

`n8n` · `Groq (gpt-oss-120b/20b + Whisper)` · `Google Gemini 2.5 Flash / Audio` · `OpenRouter Free` · `NVIDIA NIM` · `Supabase` · `PostgreSQL` · `Notion` · `Slack` · `Hermes Agent` · `OpenClaw` · `Google Workspace APIs` · `Cloudflare Tunnel` · `Docker` · `Python` · `ReportLab`

---

## Repository Layout

```text
.
├── docs/                           # Architecture, policy, and design decisions
├── infrastructure/                 # V2 Docker Compose configuration (n8n + Postgres)
├── skills/                         # Playbooks (e.g., email-playbook.md)
├── tools/                          # Local utilities (hermes_pc_bridge.py, videos_ai_sync.py, weekly_backup.py)
├── backups/                        # Gitignored automated weekly disaster-recovery zip snapshots (last 4 kept)
├── workflow-exports/               # Reviewed, secret-free n8n workflow templates
│   ├── Personal Agent V2 - hybrid main template.json
│   ├── Personal Agent V2 - daily 8am briefing template.json
│   ├── Personal Agent V2 - agent bridge template.json
│   ├── Personal Agent V2 - error monitor template.json
│   ├── book-os/
│   │   └── Book OS - Local KDP Build.json
│   ├── content-os/
│   │   ├── Content OS - Daily EOD Analytics.json
│   │   ├── Content OS - Approved Engine Sync.json
│   │   ├── Content OS - Weekly Summary.json
│   │   ├── Content OS - X CSV Import.json
│   │   └── Personal Agent V2 - Content OS Sub-workflow.json
│   └── sub-workflows/
│       ├── Calendar Sub-workflow.json
│       ├── Email Sub-workflow.json
│       ├── Expense Sub-workflow.json
│       ├── Notes Sub-workflow.json
│       ├── Tasks Sub-workflow.json
│       ├── YouTube & Knowledge Sub-workflow.json
│       ├── Hermes PC Sub-workflow.json
│       ├── Drive Sub-workflow.json
│       ├── Notion Sub-workflow.json
│       ├── Hero Email Assistant.json
│       ├── Voice-Note Second Brain.json
│       ├── PC Operator Sub-workflow.json
│       ├── Multi-Model Free Router.json
│       └── Weekly Disaster Recovery Backup.json
├── .env.example                    # Environment variable template
└── README.md
```

---

## Local Setup & Daily Operation

1. **Start Docker Stack:**
   ```powershell
   docker compose --env-file .env -f infrastructure/docker-compose.v2.yml up -d
   ```
2. **Import Secret-Free Templates:** Import the templates from `workflow-exports/` into n8n (`http://localhost:5679`) and connect your credentials directly inside n8n (Slack, Gemini, Google OAuth, SerpAPI, Postgres, Supabase).
3. **Optional — Start Local PC Bridge** (for Hermes/OpenClaw local PC tasks):
   ```powershell
   python tools/hermes_pc_bridge.py
   ```

## Security

Never commit `.env` files, API keys, OAuth tokens, Slack secrets, Supabase service role keys, or Cloudflare tunnel tokens. All templates in `workflow-exports/` are verified credential-free. The legacy n8n workflow on port `5678` is intentionally separate from V2.
