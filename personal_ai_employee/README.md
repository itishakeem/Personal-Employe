# Personal AI Employee - Silver Tier

Hackathon 0: Building Autonomous FTEs in 2026

## Overview

A local-first, file-based autonomous AI Employee powered by Claude Code. Monitors your vault for tasks, plans execution via Claude, routes to skills, and supports human-in-the-loop approval for sensitive actions.

## Architecture

```
External Sources (Gmail, Files)
         |
         v
+-------------------------+
|   PERCEPTION LAYER      |
|  file_watcher.py        |  <- Monitors vault/Inbox/
|  gmail_watcher.py       |  <- Monitors Gmail (unread important)
|  approval_watcher.py    |  <- Monitors vault/Approved/ (HITL)
+-----------+-------------+
            v
+-------------------------+
|   OBSIDIAN VAULT        |
|  /Inbox                 |  <- Drop files here
|  /Needs_Action          |  <- Tasks awaiting processing
|  /Plans                 |  <- JSON execution plans
|  /Pending_Approval      |  <- HITL approval requests
|  /Approved              |  <- Human-approved actions
|  /Rejected              |  <- Human-rejected actions
|  /Done                  |  <- Completed tasks
|  /Logs                  |  <- Audit trail
|  Dashboard.md           |  <- Real-time status
|  Company_Handbook.md    |  <- AI behavior rules
+-----------+-------------+
            v
+-------------------------+
|   ORCHESTRATOR          |
|  [1/5] Detect task      |
|  [2/5] Plan via Claude  |
|  [3/5] Route to skills  |  <- or create HITL approval
|  [4/5] Save to Logs     |
|  [5/5] Dashboard + Done |
+-----------+-------------+
            v
+-------------------------+
|   SKILLS + MCP          |
|  analyze_file.py        |  <- File metadata analysis
|  summarize_text.py      |  <- Text summarization
|  update_ui.py           |  <- Dashboard updates
|  email_server.py        |  <- Draft/send emails (SMTP)
+-------------------------+
```

## Project Structure

```
personal_ai_employee/
├── .claude/skills/            # Claude Agent Skills (.md format)
│   ├── analyze_file.md
│   ├── summarize_text.md
│   ├── update_dashboard.md
│   ├── plan_task.md
│   └── approval_workflow.md
├── vault/                     # All state lives here (Obsidian vault)
│   ├── Dashboard.md
│   ├── Company_Handbook.md
│   ├── Inbox/
│   ├── Needs_Action/
│   ├── Plans/
│   ├── Pending_Approval/
│   ├── Approved/
│   ├── Rejected/
│   ├── Done/
│   └── Logs/
├── watchers/
│   ├── file_watcher.py        # Monitors vault/Inbox (watchdog)
│   ├── gmail_watcher.py       # Monitors Gmail API
│   └── approval_watcher.py    # HITL approval handler
├── orchestrator/
│   └── orchestrator.py        # 5-stage pipeline + Claude reasoning
├── skills/
│   ├── analyze_file.py
│   ├── summarize_text.py
│   └── update_ui.py
├── mcp_servers/
│   └── email_server.py        # Email draft/send via SMTP
├── scheduler.py               # Process manager + OS scheduling
├── requirements.txt
├── .env.example
└── README.md
```

## Setup

1. **Install dependencies:**
   ```bash
   cd personal_ai_employee
   pip install -r requirements.txt
   ```

2. **Configure environment:**
   ```bash
   cp .env.example .env
   # Edit .env with your SMTP credentials (for email)
   ```

3. **Gmail Watcher (optional):**
   - Enable Gmail API in Google Cloud Console
   - Download `credentials.json` to project root
   - First run will open browser for OAuth consent

4. **Verify Claude Code:**
   ```bash
   claude --version
   ```

## Running

### Option A: All services at once (recommended)
```bash
python scheduler.py
```

### Option B: Individual services
```bash
# Terminal 1: File watcher
python watchers/file_watcher.py

# Terminal 2: Orchestrator
python orchestrator/orchestrator.py

# Terminal 3: Approval watcher
python watchers/approval_watcher.py

# Terminal 4 (optional): Gmail watcher
python watchers/gmail_watcher.py
```

### Auto-start on login
```bash
# Windows
python scheduler.py --register

# Linux/Mac
# Add to crontab: @reboot python /path/to/scheduler.py
```

## Testing

```bash
# Drop a file into Inbox
echo "Review Q1 budget and flag overspending" > vault/Inbox/budget_review.txt
```

Expected flow:
1. File watcher creates `vault/Needs_Action/budget_review.md`
2. Orchestrator detects it, asks Claude for a plan
3. Plan saved to `vault/Plans/budget_review_plan.json`
4. Skills execute (if needed)
5. Results logged to `vault/Logs/`
6. Dashboard.md updated with completion status
7. Task moved to `vault/Done/`

## Human-in-the-Loop

For sensitive actions (email drafts, payments):
1. Orchestrator creates approval file in `vault/Pending_Approval/`
2. **You review** the file in Obsidian
3. Move to `vault/Approved/` to execute, or `vault/Rejected/` to cancel
4. Approval watcher detects and executes the action

## Security

- `DRY_RUN=true` by default (no real emails sent)
- Credentials stored in `.env` (never committed)
- All actions logged to `vault/Logs/`
- Sensitive actions require human approval
- Original files in Inbox are never deleted

## Tier Compliance

| Requirement | Status |
|---|---|
| Obsidian vault with Dashboard.md + Company_Handbook.md | Done |
| File system watcher | Done |
| Gmail watcher | Done |
| Claude Code reasoning loop with Plan files | Done |
| Skill modules (Agent Skills format) | Done |
| MCP server for email | Done |
| Human-in-the-loop approval workflow | Done |
| Scheduling via Task Scheduler | Done |
| Audit logging | Done |
