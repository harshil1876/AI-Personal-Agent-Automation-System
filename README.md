# AI Personal Agent & Automation System (Personal AI OS V2)

> A self-hosted, multi-agent Personal AI Executive Assistant powered by n8n, Google Gemini, Supabase, PostgreSQL, Hermes Agent, and OpenClaw — controlled from a single unified Slack interface (Desktop & Mobile).

![Status](https://img.shields.io/badge/status-active-brightgreen)
![Self-hosted](https://img.shields.io/badge/deployment-self--hosted-blue)
![Architecture](https://img.shields.io/badge/architecture-hybrid%20sub--workflows-purple)

## Overview

This system turns **Slack** (Desktop and Mobile) into a unified remote control for your productivity, intelligence briefings, cloud memory, and local Windows PC automation.

Incoming requests in Slack route through a **Cloudflare Tunnel** to a self-hosted **n8n V2** instance running in Docker. The **Hybrid Main AI Agent** (Google Gemini 2.5 Flash) delegates specialized actions to modular domain sub-workflows, persists conversation memory in **PostgreSQL**, stores long-term knowledge and cross-agent shared context in **Supabase**, and delegates local Windows PC tasks to **Hermes Agent / OpenClaw** via a local HTTP bridge.

---

## Capabilities

### 1. Unified Slack Assistant (`#personal-agent-v2`)
- Natural-language chat from Slack Desktop or Mobile with bot-loop prevention and `Asia/Kolkata` timezone-aware date/time handling (`runtime_now`).
- **Google Calendar:** Create, list, find, update, and delete events with conflict checking.
- **Gmail:** Search, read, summarize, create safe drafts, and send confirmed emails.
- **Expense Tracking (Google Sheets):** Retrieve, add, and update expenses using exact row IDs.
- **Notes (Google Docs):** Create, read, and append/update notes without accidental overwrites.
- **Task Management (Google Tasks):** Create, list, update, complete, and delete tasks with due dates.
- **Web Search & Math:** Live web search via SerpAPI and exact arithmetic via Calculator.
- **Google Drive (Ready):** Search Drive files and folders via the Drive sub-workflow template.

### 2. Daily 8:00 AM IST Intelligence & Email Briefing (Catch-Up Safe)
- Runs every 30 minutes with a **Supabase Catch-Up Gate** (`daily_briefings` table): if the PC/Docker is off at 8:00 AM and booted later in the day, it still delivers today's briefing automatically once and never duplicates.
- **AI & Technology Pulse:** Aggregates Reddit (`r/LocalLLaMA`, `r/artificial`), Hacker News, YouTube AI channels, Medium AI, and Google News.
- **Business & Geopolitics:** Aggregates India and Global business & geopolitics headlines.
- **Important Emails Digest:** Summarizes important Gmail messages from yesterday and today (with graceful fallback if OAuth needs reconnect).

### 3. YouTube Full-Video Analyst & Cloud Knowledge Base
- Paste any YouTube URL in Slack to extract transcript/metadata, generate an executive brief + key takeaways, and archive it permanently in Supabase (`knowledge_items`).
- Save and recall long-term personal preferences, facts, and rules in Supabase (`clone_memory`).

### 4. Local PC Auto-Delegation & Cross-Agent Shared Memory
- **Hermes Agent & OpenClaw Integration:** Local Windows PC tasks (reading local files/PDFs/folders, running scripts, deep research) are delegated via `tools/hermes_pc_bridge.py` (`http://host.docker.internal:8787/run`) and the `Personal Agent V2 - Hermes & OpenClaw Bridge` webhook.
- **Shared Context (`shared_context`):** Cross-channel/cross-agent memory in Supabase so n8n, Hermes Agent, and OpenClaw share recent context.

### 5. Safety, Audit Trail & Error Monitoring
- Global **Error & OAuth Monitor** (`Personal Agent V2 - Error & OAuth Monitor`) logs workflow/credential failures to Supabase (`action_audit_log`) and sends instant alerts to `#personal-agent-v2` (and `#content-os` for Content OS workflows).

### 6. Content OS — `Videos AI` Growth & Analytics Engine
- Companion repository: **[Content-OS](https://github.com/harshil1876/Content-OS)** · Live Dashboard: `https://content-os-dashboard.vercel.app`
- **Multi-Platform Live Sync (`cosEodScan000001`):** Pulls real **YouTube Data API v3 + YouTube Analytics API** (Shorts vs. Long-Form, Views, AVD, Watch Time, Subscribers), **Instagram Graph API v22.0** (Views, Reach, Watch Time, Followers), and **X CSV Imports** (`cosXImport000002`) into Notion with permanent per-video upsert (zero duplicate rows).
- **Slack `#content-os` Assistant (`cosSlackAgent004`):** Ask for platform totals, request 8-point audits, trigger `sync now`, or run `approve <id>` / `reject <id>` from Slack Desktop or Mobile.
- **Weekly Digest (`cosWeeklyDigest5`):** Posts a Sunday 9:00 PM IST Content OS performance summary to `#personal-agent-v2`.
- **CEO-Governed Local Sync (`cosApprovedSync3` + `tools/videos_ai_sync.py`):** Enforces a 48-hour data guardrail, 4–5 video batch pattern rule, semantic deduplication, and append-only syncing into `Videos AI` with timestamped backups.
- **Web Dashboard Features:** Recharts YT Studio graphs, dedicated `/platform/[slug]` & `/video/[id]` pages, `/pipeline` ideas tracker, multi-turn `/updates` Counter-Question Chat in Supabase, and credit-guarded **Apify Competitor Radar** + **vidIQ MCP** intelligence.

### 7. Book OS — Amazon KDP Publishing House & AI Studio
- Companion repository: **[Book-OS](https://github.com/harshil1876/Book-OS)** · Live Dashboard: `https://book-os-dashboard-chi.vercel.app`
- **Shared Cloud Brain:** Uses the same **Supabase (`personal-ai-os`)** and **Notion (`Book OS — KDP Publishing Tracker`)** workspace for persistent manuscripts, CEO Strategy Chat threads, and KDP royalty logs.
- **Live Market & Publishing Engine:** Combines the free **Google Books API**, **Gemini 2.5 Flash-Lite + NVIDIA NIM** recommendations, Recharts royalty/stage analytics, and a local Python exporter (`engine/kdp_engine.py`) producing KDP-ready `.epub`, `6"×9"` `.pdf`, `1600×2560` covers, and KDP Upload Sheets.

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

`n8n` · `Google Gemini 2.5 Flash` · `Supabase` · `PostgreSQL` · `Slack` · `Hermes Agent` · `OpenClaw` · `Google Workspace APIs` · `SerpAPI` · `Cloudflare Tunnel` · `Docker` · `Python`

---

## Repository Layout

```text
.
├── docs/                           # Architecture, policy, and design decisions
├── infrastructure/                 # V2 Docker Compose configuration (n8n + Postgres)
├── tools/                          # Local utilities including hermes_pc_bridge.py
├── workflow-exports/               # Reviewed, secret-free n8n workflow templates
│   ├── Personal Agent V2 - hybrid main template.json
│   ├── Personal Agent V2 - daily 8am briefing template.json
│   ├── Personal Agent V2 - agent bridge template.json
│   ├── Personal Agent V2 - error monitor template.json
│   └── sub-workflows/
│       ├── Calendar Sub-workflow.json
│       ├── Email Sub-workflow.json
│       ├── Expense Sub-workflow.json
│       ├── Notes Sub-workflow.json
│       ├── Tasks Sub-workflow.json
│       ├── YouTube & Knowledge Sub-workflow.json
│       ├── Hermes PC Sub-workflow.json
│       └── Drive Sub-workflow.json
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
