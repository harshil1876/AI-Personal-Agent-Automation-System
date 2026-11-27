# Personal Agent Project Handoff

Complete context for Antigravity development and continuation

Prepared on 27 November 2026 | Timezone: Asia/Calcutta

## Purpose

This document is the complete handoff for the AI Personal Agent and Automation System. It explains what has been built, why the architecture was chosen, how the local environment works, which integrations are connected, which files exist, and what Antigravity must do next. It contains no passwords, tokens, OAuth secrets, Slack secrets, or personal data.

## Executive Summary

The project is a self-hosted personal AI executive assistant. A user sends natural-language requests in Slack. n8n receives the request, Google Gemini interprets it and selects tools, PostgreSQL stores conversational memory, and connected Google services perform actions such as managing calendar events, reading or sending email, tracking expenses, creating notes, managing tasks, and searching the web.

| Area | Current decision |
| --- | --- |
| Primary model | Google Gemini API; local Ollama models are not currently used |
| Orchestration | Self-hosted n8n |
| Interface | Slack bot named HP Personal Assistant |
| Persistent memory | Local PostgreSQL in Docker |
| External access | Cloudflare Tunnel with personalaios.app |
| Timezone | Asia/Kolkata |
| Development ports | Legacy V1: 5678; V2: 5679 |

## Project History

### Initial vision

The original vision was a Personal AI OS: an assistant that manages productivity, communication, scheduling, information retrieval, personal organization, and future extensible automations from natural-language commands.

### Phase 1 foundation

- Created the Personal Agent V2 project structure and documentation.
- Created Docker Compose infrastructure for isolated V2 services.
- Added PostgreSQL persistence with a named Docker volume.
- Protected local environment files with `.gitignore`.
- Kept the original V1 workflow and port 5678 untouched.

### Phase 2 Slack and Cloudflare

- Registered and connected the `personalaios.app` domain to Cloudflare.
- Created the Cloudflare Tunnel named `personal-agent-v2`.
- Configured `hooks.personalaios.app` to route to `http://localhost:5679`.
- Installed a Windows Cloudflare connector.
- Created and installed the `HP Personal Agent` Slack app.
- Verified Slack production webhook delivery through Cloudflare.

### Working V2 agent

- Created a Slack Trigger connected to an n8n AI Agent.
- Connected Gemini, Slack, Google services, SerpAPI, and utility tools.
- Replaced Simple Memory with PostgreSQL Chat Memory.
- Added runtime date and time context for correct today and tomorrow handling.
- Added bot-user filtering to prevent Slack self-response loops.

### Repository preparation

- Created a professional README and pushed the project to GitHub.
- Added secret-free workflow templates and import guides.
- Generated five domain sub-workflows and a hybrid main-workflow template.

## Current Architecture

The current flow is: Slack User -> Slack App -> Cloudflare Tunnel -> n8n Personal Agent V2 on localhost:5679 -> Gemini AI Agent -> PostgreSQL memory and Google or SerpAPI tools -> Slack response.

## Target Hybrid Architecture

The target flow is: Slack Trigger -> Main AI Agent -> Slack Response. The Main AI Agent uses Gemini Chat Model and PostgreSQL Chat Memory and delegates complex domains to Calendar, Email, Expense, Notes, and Tasks sub-workflows.

| Component | Responsibility |
| --- | --- |
| Main workflow | Slack entry, Gemini routing, session memory, response delivery |
| Calendar sub-workflow | Create, list, find, update, and delete events |
| Email sub-workflow | Search, read, summarize, draft, and send Gmail |
| Expense sub-workflow | Insert and retrieve Google Sheets expenses |
| Notes sub-workflow | Create, read, and update Google Docs notes |
| Tasks sub-workflow | Create, list, update, complete, and delete tasks |

## Integrations and Credentials

Credentials belong inside n8n and must never be stored in GitHub or pasted into chat.

| Integration | Purpose | Required credential |
| --- | --- | --- |
| Slack | Receive messages and send replies | Slack OAuth or bot credential |
| Google Gemini | Reasoning and tool selection | Gemini API credential |
| Google Calendar | Create, find, update, and delete events | Google OAuth credential |
| Gmail | Read, summarize, draft, and send email | Google OAuth credential |
| Google Sheets | Expense tracking | Google OAuth credential |
| Google Docs | Notes management | Google OAuth credential |
| Google Tasks | Task management | Google OAuth credential |
| SerpAPI | Current web search | SerpAPI credential |
| PostgreSQL | Persistent chat memory | Local PostgreSQL credential |
| Cloudflare Tunnel | External webhook ingress | Local connector token; never commit |

## Important Ports and URLs

| Purpose | Address |
| --- | --- |
| V2 n8n editor | `http://localhost:5679` |
| Legacy V1 n8n editor | `http://localhost:5678` |
| Production webhook hostname | `https://hooks.personalaios.app` |
| Cloudflare tunnel | `personal-agent-v2` |

The localhost editor is not a public portfolio URL. The Cloudflare hostname is used for webhook delivery. A local laptop must remain powered on with Docker and the Cloudflare connector running for this deployment to operate.

## Repository Contents

The repository root is `C:\Users\Harshil\Projects\Personal Agent`. Important files are `README.md`, `.env.example`, `.gitignore`, `infrastructure/docker-compose.v2.yml`, the `docs` folder, the `tools` folder, `workflow-exports/Personal Agent V2 - import template.json`, `workflow-exports/Personal Agent V2 - hybrid main template.json`, and the five JSON files in `workflow-exports/sub-workflows/`.

GitHub repository: `https://github.com/harshil1876/AI-Personal-Agent-Automation-System`

## Docker and PostgreSQL Setup

The V2 Compose file runs n8n on host port 5679 and PostgreSQL internally on port 5432. Both services use restart policies and persistent Docker volumes. The local `.env` contains the PostgreSQL password and is ignored by Git. The database is `personal_agent_v2`, with user `personal_agent_v2`. PostgreSQL has a health check and should report healthy before memory work.

## Important Fixes Already Made

| Problem | Root cause or fix |
| --- | --- |
| Slack repeated replies | Bot was triggering itself; ignore `hp_personal_assistant` in Slack Trigger |
| Slack URL verification failure | Stale or incorrect webhook; use the fresh production URL from the active trigger |
| Wrong calendar dates | Agent lacked runtime context; pass `runtime_now` and Asia/Kolkata explicitly |
| Gemini function-call error | Old incompatible history; use a clean stable session key when necessary |
| PostgreSQL test error | Slack cannot listen for test and production events simultaneously |
| Expense update failure | Match Google Sheets on exact ID; do not use a fixed row number |
| Partial email success | Tool can succeed while final Gemini response fails; add audit and idempotency before retries |

## Build Plan for Antigravity

### Phase 1 Stabilize Architecture

- Export a backup of the current working V2 workflow.
- Import the five domain sub-workflows without activating them.
- Configure credentials directly in each sub-workflow.
- Import the hybrid main template as a new workflow.
- Map each main tool node to its matching sub-workflow.
- Keep the working workflow as rollback protection.

### Phase 2 Improve Intelligence

- Classify requests into calendar, email, expense, notes, tasks, search, or general conversation.
- Pass `userMessage`, `sessionId`, `runtime_now`, and `timezone` to sub-workflows.
- Use supplied `runtime_now` as the source of truth.
- Never guess missing dates, recipients, amounts, or event titles.

### Phase 3 Complete Tools

- Finish calendar create, lookup, update, delete, and conflict handling.
- Finish Gmail search, summary, draft, confirmation, and send.
- Finish expense add, retrieve, and exact-row update.
- Finish Docs notes and Google Tasks operations.
- Keep SerpAPI for current information.

### Phase 4 Safety

- Confirm before sending email, deleting data, changing meetings, or modifying expenses.
- Use event IDs and spreadsheet row IDs for updates.
- Never report success without a successful tool result.
- Add duplicate checks or idempotency for side effects.

### Phase 5 Memory

- Use a stable Slack-user session ID.
- Keep PostgreSQL history persistent.
- Separate short-term chat history from long-term preferences.
- Add a controlled memory reset and deletion procedure.

### Phase 6 Observability and Deployment

- Save successful and failed production executions.
- Add error notifications and audit logs.
- Add PostgreSQL backup and restore instructions.
- Upgrade the Cloudflare connector.
- Plan an always-on host for true 24/7 operation.

## Final Verification Checklist

Perform this after the build phases are complete. Run tests through Slack and inspect n8n Executions.

- Docker containers are healthy and n8n opens on port 5679.
- Cloudflare connector is connected and the webhook hostname reaches V2 n8n.
- Slack receives one response without bot self-loops.
- PostgreSQL memory survives an n8n restart.
- Calendar create, list, update, delete, and conflict detection work.
- Gmail retrieval, summary, draft, and confirmed send work.
- Expense insert, lookup, and exact-row update work.
- Notes and Tasks operations work.
- Search uses SerpAPI for current information.
- Dates use Asia/Kolkata and today or tomorrow are correct.
- Failed operations do not produce false success messages.
- Retries do not duplicate emails, events, or expenses.
- The old V1 workflow remains untouched.

## Antigravity Starting Prompt

Paste this prompt after giving Antigravity this document and opening the repository:

> You are continuing the Personal Agent V2 project described in this handoff. First inspect the repository, Docker Compose file, workflow templates, and README. Do not modify the legacy n8n workflow on port 5678. Do not request or expose credentials. Work in phases, preserve backups, and do not activate imported workflows or perform side-effect actions until I approve them. Start by producing a non-destructive implementation checklist for Phase 1 and identify any n8n node-version or template-mapping issues before changing files or workflows.

## Rules for Continuation

- Never modify or delete the legacy V1 workflow, credentials, or Cloudflare route.
- Never commit `.env` files, tokens, OAuth secrets, Slack secrets, or personal data.
- Never send email, modify a calendar, delete data, or change expenses without explicit approval during testing.
- Keep the old working V2 workflow until the hybrid workflow passes final verification.
- Use n8n Executions and the first failed node for debugging.
- Prefer root-cause fixes over prompt-only workarounds.

## Handoff Conclusion

The project has progressed from an isolated n8n foundation to a working Slack-connected personal AI assistant with Gemini, Google tools, PostgreSQL memory, Docker infrastructure, Cloudflare ingress, and a planned hybrid sub-workflow architecture. The next major milestone is safely importing, wiring, hardening, and verifying the hybrid architecture without disturbing the known-working workflow.
