# email_server.py
# Silver Tier - Email MCP Server
# Exposes email actions (draft, send) as MCP-compatible tools.
# Uses SMTP for sending. Requires .env configuration.
#
# Setup:
#   1. Copy .env.example to .env
#   2. Fill in SMTP credentials (Gmail app password recommended)
#   3. Run: python mcp_servers/email_server.py

import os
import json
import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timezone
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None

PROJECT_ROOT = Path(__file__).resolve().parent.parent
LOGS_DIR = PROJECT_ROOT / "vault" / "Logs"
PENDING_APPROVAL_DIR = PROJECT_ROOT / "vault" / "Pending_Approval"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

# Load environment
if load_dotenv:
    load_dotenv(PROJECT_ROOT / ".env")

DRY_RUN = os.getenv("DRY_RUN", "true").lower() == "true"
SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
SENDER_EMAIL = os.getenv("SENDER_EMAIL", SMTP_USER)


def log_action(action_type, target, params, result):
    """Log every action for audit trail."""
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    log_entry = {
        "timestamp": timestamp,
        "action_type": action_type,
        "actor": "email_mcp_server",
        "target": target,
        "parameters": params,
        "dry_run": DRY_RUN,
        "result": result,
    }

    log_file = LOGS_DIR / f"{date_str}_mcp_actions.json"
    existing = []
    if log_file.exists():
        try:
            existing = json.loads(log_file.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            existing = []

    existing.append(log_entry)
    log_file.write_text(json.dumps(existing, indent=2), encoding="utf-8")


def draft_email(to, subject, body):
    """
    Draft an email — saves to Pending_Approval for HITL review.
    Does NOT send directly.
    """
    PENDING_APPROVAL_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    safe_subject = "".join(
        c if c.isalnum() or c in " _-" else "_" for c in subject
    )[:40]
    filename = f"EMAIL_SEND_{safe_subject}.md"

    content = f"""---
type: approval_request
action: send_email
to: {to}
subject: {subject}
created: {timestamp}
status: pending
---

## Email Draft
**To:** {to}
**Subject:** {subject}

{body}

## To Approve
Move this file to vault/Approved/ folder.

## To Reject
Move this file to vault/Rejected/ folder.
"""
    filepath = PENDING_APPROVAL_DIR / filename
    filepath.write_text(content, encoding="utf-8")

    log_action("email_draft", to, {"subject": subject}, "draft_saved")
    logger.info(f"Email draft saved for approval: {filename}")

    return {"status": "draft_saved", "approval_file": filename}


def send_email(to, subject, body):
    """
    Send an email via SMTP. Only called after human approval.
    Respects DRY_RUN mode.
    """
    if DRY_RUN:
        logger.info(f"[DRY RUN] Would send email to {to}: {subject}")
        log_action("email_send", to, {"subject": subject}, "dry_run")
        return {"status": "dry_run", "to": to, "subject": subject}

    if not SMTP_USER or not SMTP_PASSWORD:
        logger.error("SMTP credentials not configured in .env")
        log_action("email_send", to, {"subject": subject}, "error_no_credentials")
        return {"status": "error", "message": "SMTP credentials not configured"}

    msg = MIMEMultipart()
    msg["From"] = SENDER_EMAIL
    msg["To"] = to
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain"))

    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.send_message(msg)

        log_action("email_send", to, {"subject": subject}, "success")
        logger.info(f"Email sent to {to}: {subject}")
        return {"status": "sent", "to": to, "subject": subject}

    except Exception as e:
        log_action("email_send", to, {"subject": subject}, f"error: {e}")
        logger.error(f"Failed to send email: {e}")
        return {"status": "error", "message": str(e)}


# MCP-compatible tool definitions (for Claude Code configuration)
TOOLS = {
    "draft_email": {
        "description": "Draft an email and save for human approval",
        "parameters": {
            "to": "Recipient email address",
            "subject": "Email subject line",
            "body": "Email body text",
        },
        "function": draft_email,
    },
    "send_email": {
        "description": "Send an approved email via SMTP",
        "parameters": {
            "to": "Recipient email address",
            "subject": "Email subject line",
            "body": "Email body text",
        },
        "function": send_email,
    },
}


def handle_request(tool_name, params):
    """Handle an MCP tool invocation."""
    if tool_name not in TOOLS:
        return {"error": f"Unknown tool: {tool_name}"}

    func = TOOLS[tool_name]["function"]
    return func(**params)


if __name__ == "__main__":
    # Standalone test mode
    logger.info(f"Email MCP Server ready (DRY_RUN={DRY_RUN})")
    logger.info(f"Available tools: {list(TOOLS.keys())}")

    # Example: draft an email
    result = draft_email(
        to="test@example.com",
        subject="Test Draft",
        body="This is a test email draft from the AI Employee.",
    )
    logger.info(f"Draft result: {result}")
