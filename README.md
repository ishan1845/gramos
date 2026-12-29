# GramOS

**"Speak your problem once. GramOS files it and follows it up."**

**Live Demo:** [https://gramos-alpha.vercel.app](https://gramos-alpha.vercel.app)

GramOS is a voice-first helper for existing grievance systems, not a replacement, and is not connected to them.

GramOS is a bilingual (Gujarati and English) village grievance filing and follow-up agent built with FastAPI, SQLite, plain HTML/CSS/JS, and Gemini API (with full offline keyword-rule fallback).

## Problem
Villagers often face barriers when filing local civic grievances (water, electricity, roads, sanitation): forms are complex, required details are missed, and once filed, cases stall without follow-up or escalation.

## Solution
GramOS lets a villager speak (via browser 16 kHz mono WAV recording + Gemini transcription) or type their issue in Gujarati or English. The agent extracts structured fields, asks for one missing field at a time, requires explicit villager confirmation before submitting, tracks deadlines, escalates overdue cases, and reopens unfixed issues.

## What Makes It Agentic
- **State-driven tool execution (`agent.py`)**: Reads case state and executes plain tool functions (`create_case`, `ask_details`, `submit_case`, `check_status`, `send_reminder`, `escalate`, `reopen`).
- **Model suggests, code enforces**: Gemini only suggests extracted fields, department, and priority. Python code in `rules.py` and `agent.py` enforces all transitions, confirmation gates, deadlines, and single-escalation-per-deadline guarantees.
- **Full decision auditability**: Every agent action and its reason is recorded in `agent_log` and visible in the **Agent Log** tab.

## Architecture

```mermaid
flowchart TD
    U[Villager / Officer Browser UI] -->|Text or 16kHz WAV| API[FastAPI main.py]
    API --> LLM[llm.py: Gemini API or Offline Keyword Rules]
    API --> AG[agent.py: Agent Tools & State Machine]
    AG --> RU[rules.py: Deadlines, Ward Normalization, 12-Digit Masking]
    AG --> DB[(SQLite db.py: cases, history, agent_log, meta clock)]
```

## Setup Steps
1. Create a virtual environment and install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Copy `.env.example` to `.env` and add your `GEMINI_API_KEY` (optional; if omitted or if API calls fail, GramOS runs in **offline mode** using Gujarati/English keyword rules):
   ```env
   GEMINI_API_KEY=your_gemini_api_key_here
   GEMINI_MODEL=gemini-3.5-flash-lite
   ```
3. Run tests:
   ```bash
   python -m pytest -v
   ```
4. Start the app:
   ```bash
   uvicorn main:app --reload
   ```
   Open `http://127.0.0.1:8000` in your browser.

## Safety Rules
- **Confirmation gate**: Nothing is submitted without explicit villager confirmation (`confirm=true`).
- **Sensitive data masking**: Never asks for Aadhaar or bank details; any 12-digit number (with or without spaces/hyphens, ASCII or Gujarati digits) is masked to `XXXX-XXXX-XXXX` before saving or sending to Gemini.
- **Dummy data only**: UI displays a banner reminding users to use dummy names and data only.

## Limitations
- **Mock officer portal**: The Officer tab is a local mock portal with no real government integration.
- **Demo rules**: Department deadlines (Water 2d, Electricity 2d, Roads 7d, Sanitation 3d, General 5d) are invented for the demo.
- **No login / authentication**: Single-tenant local demo without user accounts.
- **Simulated clock**: "Skip 3 days" advances a stored day offset in SQLite to demonstrate deadline escalation.

## Future Scope
- Real authentication and role-based access for villagers and panchayat officers.
- SMS / WhatsApp notifications for status updates and reminders.
- Integration with district grievance portals.
