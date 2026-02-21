# update_ui.py
# Skill: Update the vault Dashboard with task status information.
# Does NOT call Claude — pure local logic only.

from datetime import datetime, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DASHBOARD_PATH = PROJECT_ROOT / "vault" / "Dashboard.md"


def run(input_data):
    """
    Update the Dashboard.md file with current task information.

    Args:
        input_data: dict with keys:
            - task_name: str
            - task_type: str
            - status: str
            - execution_steps: list[str]

    Returns:
        dict with update results
    """
    task_name = input_data.get("task_name", "unknown")
    task_type = input_data.get("task_type", "unknown")
    status = input_data.get("status", "processed")
    steps = input_data.get("execution_steps", [])

    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    # Build new dashboard entry
    entry = f"\n### {task_name}\n"
    entry += f"- **Type:** {task_type}\n"
    entry += f"- **Status:** {status}\n"
    entry += f"- **Updated:** {timestamp}\n"
    if steps:
        entry += "- **Steps:**\n"
        for step in steps:
            entry += f"  - {step}\n"

    # Append to dashboard
    if DASHBOARD_PATH.exists():
        current = DASHBOARD_PATH.read_text(encoding="utf-8")
    else:
        current = "# Dashboard\n"

    DASHBOARD_PATH.write_text(current + entry, encoding="utf-8")

    return {
        "skill": "update_ui",
        "task_name": task_name,
        "dashboard_updated": True,
        "timestamp": timestamp,
    }
