# file_watcher.py
# Bronze Tier - File Watcher
# Watches the vault/Inbox folder for new task files.
# When a new file appears, creates a task file in vault/Needs_Action/.

import os
import time
import logging
from datetime import datetime, timezone
from pathlib import Path

from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

# Resolve paths relative to the project root (one level up from watchers/)
PROJECT_ROOT = Path(__file__).resolve().parent.parent
INBOX_DIR = PROJECT_ROOT / "vault" / "Inbox"
NEEDS_ACTION_DIR = PROJECT_ROOT / "vault" / "Needs_Action"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)


class InboxHandler(FileSystemEventHandler):
    """Handles new file creation events in vault/Inbox/."""

    def on_created(self, event):
        if event.is_directory:
            return

        src_path = Path(event.src_path)
        filename = src_path.name
        logger.info(f"New file detected: {filename}")

        task_filename = f"{src_path.stem}.md"
        task_path = NEEDS_ACTION_DIR / task_filename

        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

        content = f"""---
type: file_task
original_filename: {filename}
status: pending
created_at: {timestamp}
---

## Task Description
A new file was added to Inbox.
Analyze this file and determine required actions.
"""

        task_path.write_text(content, encoding="utf-8")
        logger.info(f"Task file created: {task_filename}")


def main():
    # Ensure watched directories exist
    INBOX_DIR.mkdir(parents=True, exist_ok=True)
    NEEDS_ACTION_DIR.mkdir(parents=True, exist_ok=True)

    observer = Observer()
    observer.schedule(InboxHandler(), str(INBOX_DIR), recursive=False)
    observer.start()
    logger.info(f"Watcher started — monitoring {INBOX_DIR}")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
        logger.info("Watcher stopped.")

    observer.join()


if __name__ == "__main__":
    main()
