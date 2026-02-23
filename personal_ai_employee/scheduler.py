# scheduler.py
# Silver Tier - Task Scheduler
# Runs all watchers and orchestrator as managed subprocesses.
# Can also be registered with Windows Task Scheduler or cron.
#
# Usage:
#   python scheduler.py              # Run all services
#   python scheduler.py --register   # Register with Windows Task Scheduler
#   python scheduler.py --unregister # Remove from Windows Task Scheduler

import os
import sys
import signal
import subprocess
import time
import logging
import platform
import argparse
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

# Services to manage
SERVICES = {
    "file_watcher": {
        "script": PROJECT_ROOT / "watchers" / "file_watcher.py",
        "description": "File System Watcher (vault/Inbox)",
    },
    "gmail_watcher": {
        "script": PROJECT_ROOT / "watchers" / "gmail_watcher.py",
        "description": "Gmail Watcher (requires credentials.json)",
        "optional": True,
    },
    "linkedin_watcher": {
        "script": PROJECT_ROOT / "watchers" / "linkedin_watcher.py",
        "description": "LinkedIn Watcher (auto-post generation + inbox scan)",
    },
    "approval_watcher": {
        "script": PROJECT_ROOT / "watchers" / "approval_watcher.py",
        "description": "HITL Approval Watcher (vault/Approved)",
    },
    "orchestrator": {
        "script": PROJECT_ROOT / "orchestrator" / "orchestrator.py",
        "description": "Orchestrator (planning + skill routing)",
    },
}

processes = {}


def start_service(name, config):
    """Start a single service as a subprocess."""
    script = config["script"]
    if not script.exists():
        logger.error(f"Script not found: {script}")
        return None

    logger.info(f"Starting {name}: {config['description']}")
    proc = subprocess.Popen(
        [sys.executable, str(script)],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    processes[name] = proc
    logger.info(f"  PID: {proc.pid}")
    return proc


def stop_all():
    """Stop all running services."""
    logger.info("Stopping all services...")
    for name, proc in processes.items():
        if proc.poll() is None:
            proc.terminate()
            logger.info(f"  Stopped {name} (PID {proc.pid})")
    # Wait for graceful shutdown
    for name, proc in processes.items():
        proc.wait(timeout=5)


def monitor_services():
    """Monitor services and restart crashed ones."""
    for name, proc in list(processes.items()):
        if proc.poll() is not None:
            config = SERVICES.get(name)
            if config and not config.get("optional"):
                logger.warning(f"{name} exited (code {proc.returncode}), restarting...")
                start_service(name, config)


def register_task_scheduler():
    """Register with Windows Task Scheduler to run on login."""
    if platform.system() != "Windows":
        logger.info("Not Windows — use crontab instead:")
        logger.info(f"  @reboot {sys.executable} {Path(__file__).resolve()}")
        return

    task_name = "PersonalAIEmployee"
    script_path = Path(__file__).resolve()
    python_path = sys.executable

    cmd = (
        f'schtasks /create /tn "{task_name}" '
        f'/tr "\"{python_path}\" \"{script_path}\"" '
        f"/sc onlogon /rl highest /f"
    )
    logger.info(f"Registering task: {task_name}")
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if result.returncode == 0:
        logger.info(f"Task registered: {task_name} (runs on login)")
    else:
        logger.error(f"Failed to register: {result.stderr.strip()}")


def unregister_task_scheduler():
    """Remove from Windows Task Scheduler."""
    if platform.system() != "Windows":
        logger.info("Not Windows — remove crontab entry manually.")
        return

    task_name = "PersonalAIEmployee"
    cmd = f'schtasks /delete /tn "{task_name}" /f'
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if result.returncode == 0:
        logger.info(f"Task removed: {task_name}")
    else:
        logger.error(f"Failed to remove: {result.stderr.strip()}")


def main():
    parser = argparse.ArgumentParser(description="Personal AI Employee Scheduler")
    parser.add_argument("--register", action="store_true", help="Register with OS scheduler")
    parser.add_argument("--unregister", action="store_true", help="Remove from OS scheduler")
    args = parser.parse_args()

    if args.register:
        register_task_scheduler()
        return
    if args.unregister:
        unregister_task_scheduler()
        return

    logger.info("=== Personal AI Employee Scheduler ===")
    logger.info(f"Project root: {PROJECT_ROOT}")

    # Start all services
    for name, config in SERVICES.items():
        if config.get("optional"):
            # Check if dependencies exist
            if name == "gmail_watcher" and not (
                (PROJECT_ROOT / "credentials.json").exists()
                or (PROJECT_ROOT.parent / "credentials.json").exists()
            ):
                logger.info(f"Skipping {name} (credentials.json not found)")
                continue
        start_service(name, config)

    logger.info(f"All services started. Press Ctrl+C to stop.")

    # Handle graceful shutdown
    def shutdown(signum, frame):
        stop_all()
        sys.exit(0)

    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)

    # Monitor loop
    try:
        while True:
            monitor_services()
            time.sleep(10)
    except KeyboardInterrupt:
        stop_all()


if __name__ == "__main__":
    main()
