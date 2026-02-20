# Personal AI Employee - Bronze Tier

Hackathon 0: Building Autonomous FTEs in 2026

## Overview

This is the **Bronze Tier** foundation of the Personal AI Employee project. It establishes the core architecture using a local-first, file-based approach before introducing any external services.

## Architecture Principles

- **Local-first**: Everything runs on your machine with no cloud dependencies
- **File-based state**: All tasks, logs, and status live as files inside the `vault/` folder
- **One watcher**: A single file watcher monitors `vault/Inbox/` for new task files
- **Claude Code reasoning**: The orchestrator uses Claude Code as the reasoning engine
- **No external APIs yet**: Bronze Tier has zero external API dependencies

## Project Structure

```
personal_ai_employee/
├── vault/                  # All state lives here
│   ├── Dashboard.md        # System status overview
│   ├── Company_Handbook.md # Rules and constraints
│   ├── Needs_Action/       # Tasks awaiting processing
│   ├── Plans/              # Generated plans
│   ├── Done/               # Completed tasks
│   ├── Logs/               # Action logs
│   └── Inbox/              # Drop new tasks here
├── watchers/               # File system watchers
│   └── file_watcher.py
├── orchestrator/           # Core reasoning loop
│   └── orchestrator.py
├── skills/                 # Task-specific skill modules
├── .env.example
└── requirements.txt
```

## Getting Started

1. Copy `.env.example` to `.env`
2. Install dependencies: `pip install -r requirements.txt`
3. Logic will be implemented in subsequent steps
