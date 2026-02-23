# gmail_watcher.py
# Silver Tier - Gmail Watcher
# Monitors Gmail for new unread important emails and creates
# task files in vault/Needs_Action/ for Claude to process.
#
# Setup:
#   1. Enable Gmail API in Google Cloud Console
#   2. Download OAuth credentials to personal_ai_employee/credentials.json
#   3. pip install google-auth google-auth-oauthlib google-api-python-client
#   4. First run will open browser for OAuth consent

import os
import time
import logging
import json
import base64
from datetime import datetime, timezone
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
REPO_ROOT = PROJECT_ROOT.parent  # outer repo root where credentials.json lives
NEEDS_ACTION_DIR = PROJECT_ROOT / "vault" / "Needs_Action"

# credentials.json may be in PROJECT_ROOT or REPO_ROOT (outer directory)
if (PROJECT_ROOT / "credentials.json").exists():
    CREDENTIALS_PATH = PROJECT_ROOT / "credentials.json"
    TOKEN_PATH = PROJECT_ROOT / "token.json"
else:
    CREDENTIALS_PATH = REPO_ROOT / "credentials.json"
    TOKEN_PATH = REPO_ROOT / "token.json"

CHECK_INTERVAL = 120  # seconds between checks
SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]


def get_gmail_service():
    """Authenticate and return Gmail API service."""
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build

    creds = None
    if TOKEN_PATH.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_PATH), SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not CREDENTIALS_PATH.exists():
                logger.error(
                    f"credentials.json not found at {CREDENTIALS_PATH}. "
                    "Download it from Google Cloud Console."
                )
                raise FileNotFoundError("credentials.json not found")
            flow = InstalledAppFlow.from_client_secrets_file(
                str(CREDENTIALS_PATH), SCOPES
            )
            creds = flow.run_local_server(port=0)

        TOKEN_PATH.write_text(creds.to_json())

    return build("gmail", "v1", credentials=creds)


def get_unread_emails(service, max_results=5):
    """Fetch unread important emails."""
    results = (
        service.users()
        .messages()
        .list(userId="me", q="is:unread", maxResults=max_results)
        .execute()
    )
    return results.get("messages", [])


def get_email_details(service, msg_id):
    """Get full email details by message ID."""
    msg = service.users().messages().get(userId="me", id=msg_id).execute()
    headers = {h["name"]: h["value"] for h in msg["payload"]["headers"]}
    snippet = msg.get("snippet", "")
    return {
        "id": msg_id,
        "from": headers.get("From", "Unknown"),
        "subject": headers.get("Subject", "No Subject"),
        "date": headers.get("Date", ""),
        "snippet": snippet,
    }


def create_action_file(email_data):
    """Create a task file in Needs_Action for an email."""
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    safe_subject = "".join(
        c if c.isalnum() or c in " _-" else "_" for c in email_data["subject"]
    )[:50]
    filename = f"EMAIL_{safe_subject}_{email_data['id'][:8]}.md"
    filepath = NEEDS_ACTION_DIR / filename

    content = f"""---
type: email
from: {email_data['from']}
subject: {email_data['subject']}
received: {email_data['date']}
gmail_id: {email_data['id']}
priority: high
status: pending
created_at: {timestamp}
---

## Email Content
{email_data['snippet']}

## Suggested Actions
- [ ] Reply to sender
- [ ] Forward to relevant party
- [ ] Archive after processing
"""
    filepath.write_text(content, encoding="utf-8")
    logger.info(f"Task file created: {filename}")
    return filepath


def main():
    NEEDS_ACTION_DIR.mkdir(parents=True, exist_ok=True)

    logger.info("Gmail Watcher starting...")

    try:
        service = get_gmail_service()
    except FileNotFoundError:
        logger.error("Cannot start without credentials.json. Exiting.")
        return
    except Exception as e:
        logger.error(f"Failed to authenticate with Gmail: {e}")
        return

    logger.info("Gmail Watcher started — checking for unread important emails")

    processed_ids = set()

    try:
        while True:
            try:
                messages = get_unread_emails(service)
                for msg in messages:
                    if msg["id"] in processed_ids:
                        continue
                    email_data = get_email_details(service, msg["id"])
                    create_action_file(email_data)
                    processed_ids.add(msg["id"])
                    logger.info(
                        f"New email detected: {email_data['subject']} "
                        f"from {email_data['from']}"
                    )
            except Exception as e:
                logger.error(f"Error checking Gmail: {e}")

            time.sleep(CHECK_INTERVAL)
    except KeyboardInterrupt:
        logger.info("Gmail Watcher stopped.")


if __name__ == "__main__":
    main()
