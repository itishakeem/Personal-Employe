# linkedin_watcher.py
# Silver Tier - LinkedIn Watcher
# Monitors vault/Inbox for LinkedIn posting tasks and also
# periodically generates LinkedIn post tasks for business promotion.
#
# LinkedIn API Setup:
#   1. Create app at https://www.linkedin.com/developers/
#   2. Request "Share on LinkedIn" (w_member_social) permission
#   3. Generate access token and add to .env as LINKEDIN_ACCESS_TOKEN
#   4. Add your LinkedIn Person URN to .env as LINKEDIN_PERSON_URN

import os
import time
import logging
import json
from datetime import datetime, timezone
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None

PROJECT_ROOT = Path(__file__).resolve().parent.parent
NEEDS_ACTION_DIR = PROJECT_ROOT / "vault" / "Needs_Action"
INBOX_DIR = PROJECT_ROOT / "vault" / "Inbox"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

# Load environment
if load_dotenv:
    load_dotenv(PROJECT_ROOT / ".env")

LINKEDIN_ACCESS_TOKEN = os.getenv("LINKEDIN_ACCESS_TOKEN", "")
LINKEDIN_PERSON_URN = os.getenv("LINKEDIN_PERSON_URN", "")
# How often to check for scheduled LinkedIn posts (seconds)
CHECK_INTERVAL = int(os.getenv("LINKEDIN_CHECK_INTERVAL", "300"))
# How often to auto-generate a business post task (seconds, default 24h)
AUTO_POST_INTERVAL = int(os.getenv("LINKEDIN_AUTO_POST_INTERVAL", "86400"))


def check_linkedin_credentials():
    """Check if LinkedIn API credentials are configured."""
    if not LINKEDIN_ACCESS_TOKEN:
        logger.warning(
            "LINKEDIN_ACCESS_TOKEN not set in .env — "
            "LinkedIn posting will use HITL approval with manual posting"
        )
        return False
    if not LINKEDIN_PERSON_URN:
        logger.warning(
            "LINKEDIN_PERSON_URN not set in .env — "
            "LinkedIn posting will use HITL approval with manual posting"
        )
        return False
    return True


def create_linkedin_post_task(post_topic=None):
    """Create a task file requesting Claude to generate a LinkedIn post."""
    NEEDS_ACTION_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d_%H%M%S")

    if not post_topic:
        post_topic = "Generate a professional LinkedIn post about our business to attract clients and generate sales"

    filename = f"LINKEDIN_POST_{date_str}.md"
    filepath = NEEDS_ACTION_DIR / filename

    content = f"""---
type: linkedin_post
status: pending
created_at: {timestamp}
source: linkedin_watcher
---

## Task Description
{post_topic}

## Requirements
- Write a professional LinkedIn post suitable for business promotion
- Focus on generating sales and attracting potential clients
- Keep it concise (under 1300 characters for LinkedIn)
- Include a clear call-to-action
- Use a professional but engaging tone
- Include relevant hashtags (3-5)
"""
    filepath.write_text(content, encoding="utf-8")
    logger.info(f"LinkedIn post task created: {filename}")
    return filepath


def scan_inbox_for_linkedin_tasks():
    """Check Inbox for files that should trigger LinkedIn posts."""
    INBOX_DIR.mkdir(parents=True, exist_ok=True)
    tasks_created = 0

    for filepath in INBOX_DIR.glob("*"):
        if filepath.is_directory():
            continue
        name_lower = filepath.name.lower()
        # Detect files meant for LinkedIn posting
        if any(kw in name_lower for kw in ["linkedin", "social_post", "social-post", "business_post"]):
            content = ""
            try:
                content = filepath.read_text(encoding="utf-8")
            except Exception:
                content = f"[Could not read file: {filepath.name}]"

            create_linkedin_post_task(
                f"Create a LinkedIn post based on the following content:\n\n{content}"
            )
            tasks_created += 1

    return tasks_created


def main():
    NEEDS_ACTION_DIR.mkdir(parents=True, exist_ok=True)
    INBOX_DIR.mkdir(parents=True, exist_ok=True)

    has_credentials = check_linkedin_credentials()
    if has_credentials:
        logger.info("LinkedIn Watcher started — API credentials found")
    else:
        logger.info(
            "LinkedIn Watcher started — no API credentials, "
            "posts will go through HITL approval for manual posting"
        )

    logger.info(
        f"  Auto-post interval: {AUTO_POST_INTERVAL}s "
        f"({AUTO_POST_INTERVAL // 3600}h)"
    )
    logger.info(f"  Inbox scan interval: {CHECK_INTERVAL}s")

    last_auto_post = 0

    try:
        while True:
            # Scan inbox for LinkedIn-related files
            try:
                tasks = scan_inbox_for_linkedin_tasks()
                if tasks > 0:
                    logger.info(f"Created {tasks} LinkedIn task(s) from Inbox")
            except Exception as e:
                logger.error(f"Error scanning inbox: {e}")

            # Auto-generate a business post task periodically
            now = time.time()
            if now - last_auto_post >= AUTO_POST_INTERVAL:
                try:
                    create_linkedin_post_task()
                    last_auto_post = now
                    logger.info("Auto-generated LinkedIn business post task")
                except Exception as e:
                    logger.error(f"Error creating auto-post task: {e}")

            time.sleep(CHECK_INTERVAL)
    except KeyboardInterrupt:
        logger.info("LinkedIn Watcher stopped.")


if __name__ == "__main__":
    main()
