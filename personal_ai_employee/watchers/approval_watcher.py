# approval_watcher.py
# Silver Tier - Approval Watcher (Human-in-the-Loop)
# Monitors vault/Approved/ for files moved there by the human.
# When an approved file is detected, executes the approved action
# (e.g., sends an email via the MCP server, posts to LinkedIn) and moves to Done.

import os
import re
import sys
import time
import logging
import importlib
from pathlib import Path

from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

PROJECT_ROOT = Path(__file__).resolve().parent.parent
APPROVED_DIR = PROJECT_ROOT / "vault" / "Approved"
REJECTED_DIR = PROJECT_ROOT / "vault" / "Rejected"
DONE_DIR = PROJECT_ROOT / "vault" / "Done"
LOGS_DIR = PROJECT_ROOT / "vault" / "Logs"

# Add mcp_servers to path so we can import servers
MCP_DIR = PROJECT_ROOT / "mcp_servers"
if str(MCP_DIR) not in sys.path:
    sys.path.insert(0, str(MCP_DIR))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)


def parse_frontmatter(content):
    """Extract frontmatter key-value pairs."""
    import re

    match = re.match(r"^---\s*\n(.*?)\n---", content, re.DOTALL)
    if not match:
        return {}
    frontmatter = {}
    for line in match.group(1).strip().splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            frontmatter[key.strip()] = value.strip()
    return frontmatter


def extract_post_content(content):
    """Extract LinkedIn post content from approval file markdown."""
    # Try to find content between "## LinkedIn Post Draft" and the next "---"
    match = re.search(
        r"## LinkedIn Post Draft\s*\n(.*?)(?:\n---|\n## )", content, re.DOTALL
    )
    if match:
        return match.group(1).strip()
    # Fallback: extract body after frontmatter, before "## Post Details" or "## To Approve"
    parts = content.split("---", 2)
    if len(parts) > 2:
        body = parts[2]
        # Remove approval/reject instructions
        for marker in ["## Post Details", "## To Approve", "## To Reject"]:
            idx = body.find(marker)
            if idx != -1:
                body = body[:idx]
        return body.strip()
    return ""


def execute_approved_action(filepath):
    """Execute the action described in an approved file."""
    content = filepath.read_text(encoding="utf-8")
    frontmatter = parse_frontmatter(content)
    action = frontmatter.get("action", "")

    logger.info(f"Executing approved action: {action} from {filepath.name}")

    if action == "send_email":
        try:
            import email_server

            to = frontmatter.get("to", "")
            subject = frontmatter.get("subject", "")
            # Extract body from the markdown content (after frontmatter)
            body_match = content.split("---", 2)
            body = body_match[2].strip() if len(body_match) > 2 else ""

            result = email_server.send_email(to, subject, body)
            logger.info(f"Email action result: {result}")
        except Exception as e:
            logger.error(f"Failed to execute email action: {e}")

    elif action == "social_media_post":
        try:
            import linkedin_server

            platform = frontmatter.get("platform", "linkedin")
            visibility = frontmatter.get("visibility", "PUBLIC")

            if platform == "linkedin":
                post_content = extract_post_content(content)
                if not post_content:
                    logger.error("Could not extract post content from approval file")
                else:
                    result = linkedin_server.post_to_linkedin(post_content, visibility)
                    logger.info(f"LinkedIn post result: {result}")
            else:
                logger.warning(f"Unsupported social media platform: {platform}")
        except Exception as e:
            logger.error(f"Failed to execute social media action: {e}")

    elif action == "email_draft":
        # email_draft tasks that got approved — treat as send_email
        try:
            import email_server

            to = frontmatter.get("to", "")
            subject = frontmatter.get("subject", "")
            body_match = content.split("---", 2)
            body = body_match[2].strip() if len(body_match) > 2 else ""

            result = email_server.send_email(to, subject, body)
            logger.info(f"Email draft approved and sent: {result}")
        except Exception as e:
            logger.error(f"Failed to execute approved email draft: {e}")

    else:
        logger.warning(f"Unknown action type: {action}")

    # Move approved file to Done
    done_path = DONE_DIR / filepath.name
    filepath.rename(done_path)
    logger.info(f"Approved action completed, moved to Done: {filepath.name}")


class ApprovedHandler(FileSystemEventHandler):
    """Handles files moved into vault/Approved/."""

    def on_created(self, event):
        if event.is_directory:
            return

        filepath = Path(event.src_path)
        if not filepath.suffix == ".md":
            return

        logger.info(f"Approved file detected: {filepath.name}")

        # Small delay to ensure file is fully written
        time.sleep(1)

        try:
            execute_approved_action(filepath)
        except Exception as e:
            logger.error(f"Failed to process approved file {filepath.name}: {e}")


class RejectedHandler(FileSystemEventHandler):
    """Handles files moved into vault/Rejected/."""

    def on_created(self, event):
        if event.is_directory:
            return

        filepath = Path(event.src_path)
        logger.info(f"Rejected action: {filepath.name}")

        # Log the rejection
        from datetime import datetime, timezone

        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        log_path = LOGS_DIR / f"rejected_{filepath.stem}.md"
        log_path.write_text(
            f"# Rejected: {filepath.name}\n\n"
            f"- **Rejected at:** {timestamp}\n"
            f"- **File:** {filepath.name}\n",
            encoding="utf-8",
        )


def main():
    for d in [APPROVED_DIR, REJECTED_DIR, DONE_DIR, LOGS_DIR]:
        d.mkdir(parents=True, exist_ok=True)

    observer = Observer()
    observer.schedule(ApprovedHandler(), str(APPROVED_DIR), recursive=False)
    observer.schedule(RejectedHandler(), str(REJECTED_DIR), recursive=False)
    observer.start()
    logger.info(f"Approval Watcher started")
    logger.info(f"  Monitoring: {APPROVED_DIR}")
    logger.info(f"  Rejections: {REJECTED_DIR}")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
        logger.info("Approval Watcher stopped.")

    observer.join()


if __name__ == "__main__":
    main()
