# orchestrator.py
# Silver Tier - Full Execution Orchestrator
# Pipeline: Detect → Plan → Route Skills → Log → Dashboard → Done

import importlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import time
import logging
from datetime import datetime, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
NEEDS_ACTION_DIR = PROJECT_ROOT / "vault" / "Needs_Action"
INBOX_DIR = PROJECT_ROOT / "vault" / "Inbox"
DONE_DIR = PROJECT_ROOT / "vault" / "Done"
PLANS_DIR = PROJECT_ROOT / "vault" / "Plans"
LOGS_DIR = PROJECT_ROOT / "vault" / "Logs"
HANDBOOK_PATH = PROJECT_ROOT / "vault" / "Company_Handbook.md"
DASHBOARD_PATH = PROJECT_ROOT / "vault" / "Dashboard.md"
PENDING_APPROVAL_DIR = PROJECT_ROOT / "vault" / "Pending_Approval"

# Actions that require human approval before execution
SENSITIVE_TASK_TYPES = {"email_draft", "payment", "social_media_post", "linkedin_post"}

# Add mcp_servers to path so we can import them for LinkedIn posting
MCP_DIR = PROJECT_ROOT / "mcp_servers"
if str(MCP_DIR) not in sys.path:
    sys.path.insert(0, str(MCP_DIR))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)


def read_file(path):
    """Read a file trying multiple encodings (handles UTF-16 from Windows)."""
    for encoding in ["utf-8-sig", "utf-16", "utf-8", "latin-1"]:
        try:
            return path.read_text(encoding=encoding)
        except (UnicodeDecodeError, UnicodeError):
            continue
    return path.read_text(encoding="utf-8", errors="replace")


def parse_frontmatter(content):
    """Extract frontmatter key-value pairs from a markdown file."""
    match = re.match(r"^---\s*\n(.*?)\n---", content, re.DOTALL)
    if not match:
        return {}
    frontmatter = {}
    for line in match.group(1).strip().splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            frontmatter[key.strip()] = value.strip()
    return frontmatter


def call_claude(prompt):
    """Send a prompt to Claude Code CLI via stdin pipe."""
    cmd = "claude.cmd" if platform.system() == "Windows" else "claude"
    result = subprocess.run(
        [cmd, "-p", "--output-format", "json", "--tools", ""],
        input=prompt,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=300,
    )
    if result.returncode != 0:
        logger.error(f"Claude CLI error: {result.stderr.strip()}")
        return f"[Error] Claude CLI returned non-zero exit code.\n{result.stderr.strip()}"

    # --output-format json wraps response in {"type":"result","result":"..."}
    raw = result.stdout.strip()
    try:
        envelope = json.loads(raw)
        return envelope.get("result", raw)
    except json.JSONDecodeError:
        return raw


def extract_json(text):
    """Extract JSON object from Claude's response text."""
    # Try to find JSON inside a code block first
    match = re.search(r"```(?:json)?\s*\n?(.*?)\n?```", text, re.DOTALL)
    if match:
        text = match.group(1).strip()
    # Find the first { ... } block
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        return match.group(0)
    return text


SKILLS_DIR = PROJECT_ROOT / "skills"

# Add skills directory to Python path so we can import them
if str(SKILLS_DIR) not in sys.path:
    sys.path.insert(0, str(SKILLS_DIR))

# Registry of available skills (module name -> description)
SKILL_REGISTRY = {
    "analyze_file": "Analyze file metadata and content structure",
    "summarize_text": "Summarize text content with key metrics",
    "update_ui": "Update the vault Dashboard with task status (legacy)",
}


def run_skills(plan, task_name, original_filename, original_content):
    """Route to skill modules based on the execution plan."""
    skills_needed = plan.get("skills_needed", [])
    results = []

    for skill_name in skills_needed:
        if skill_name not in SKILL_REGISTRY:
            logger.warning(f"Unknown skill: {skill_name}, skipping")
            results.append({"skill": skill_name, "error": "Skill not found"})
            continue

        logger.info(f"Routing to skill: {skill_name}")

        try:
            module = importlib.import_module(skill_name)
            skill_input = {
                "task_name": task_name,
                "task_type": plan.get("task_type", "unknown"),
                "original_filename": original_filename,
                "original_content": original_content,
                "execution_steps": plan.get("execution_steps", []),
                "status": "processing",
            }
            output = module.run(skill_input)
            results.append(output)
        except Exception as e:
            logger.error(f"Skill {skill_name} failed: {e}")
            results.append({"skill": skill_name, "error": str(e)})

    return results


def create_approval_request(task_name, plan):
    """Create a HITL approval request for sensitive actions."""
    PENDING_APPROVAL_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    task_type = plan.get("task_type", "unknown")
    steps = plan.get("execution_steps", [])

    content = f"""---
type: approval_request
action: {task_type}
task_name: {task_name}
created: {timestamp}
status: pending
---

## Action Requires Approval

**Task:** {task_name}
**Type:** {task_type}
**Complexity:** {plan.get('complexity', 'unknown')}

### Planned Steps
"""
    for i, step in enumerate(steps, 1):
        content += f"{i}. {step}\n"

    content += """
## To Approve
Move this file to `vault/Approved/` folder.

## To Reject
Move this file to `vault/Rejected/` folder.
"""
    filepath = PENDING_APPROVAL_DIR / f"APPROVAL_{task_name}.md"
    filepath.write_text(content, encoding="utf-8")
    logger.info(f"[HITL] Approval request created: {filepath.name}")
    return filepath


def update_dashboard(task_name, plan, skills_used):
    """Append a completed task entry to Dashboard.md under Recently Completed Tasks."""
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    task_type = plan.get("task_type", "unknown")
    skills_str = ", ".join(skills_used) if skills_used else "none"

    entry = f"\n### {task_name}\n"
    entry += f"- **Type:** {task_type}\n"
    entry += f"- **Skills used:** {skills_str}\n"
    entry += f"- **Status:** Completed\n"
    entry += f"- **Completed at:** {timestamp}\n"

    if DASHBOARD_PATH.exists():
        current = DASHBOARD_PATH.read_text(encoding="utf-8")
        # Update the Last Updated timestamp
        current = re.sub(
            r"\*\*Last Updated:\*\* .*",
            f"**Last Updated:** {timestamp}",
            current,
        )
    else:
        current = (
            "# AI Employee Dashboard\n\n"
            "## System Status\n"
            "- **Tier:** Silver\n"
            "- **Status:** Online\n"
            f"- **Last Updated:** {timestamp}\n\n"
            "## Pending Messages\n"
            "- No pending messages\n\n"
            "## Active Tasks\n"
            "- No active tasks\n\n"
            "## Recently Completed Tasks\n"
        )

    DASHBOARD_PATH.write_text(current + entry, encoding="utf-8")
    logger.info("Dashboard updated")


def process_task(task_path):
    """Full execution pipeline: Plan → Route → Log → Dashboard → Done."""
    task_name = task_path.stem

    # ── Stage 1: Detect ──
    logger.info(f"[1/5] Task detected: {task_name}")

    task_content = read_file(task_path)
    frontmatter = parse_frontmatter(task_content)

    # Read original file from Inbox
    original_filename = frontmatter.get("original_filename", "")
    original_content = ""
    if original_filename:
        original_path = INBOX_DIR / original_filename
        if original_path.exists():
            original_content = read_file(original_path)
        else:
            original_content = f"[Original file not found: {original_filename}]"

    # Read handbook
    handbook_content = ""
    if HANDBOOK_PATH.exists():
        handbook_content = read_file(HANDBOOK_PATH)

    # ── Stage 2: Plan ──
    logger.info(f"[2/5] Planning task: {task_name}")
    prompt = f"""TASK: Analyze the following and return ONLY a JSON execution plan.

COMPANY RULES:
{handbook_content}

TASK FILE:
{task_content}

ORIGINAL FILE ({original_filename}):
{original_content}

Return ONLY this JSON (no markdown, no explanation, no code blocks):
{{"task_type": "email_draft|meeting_schedule|file_summary|research|budget_review|linkedin_post|social_media_post|other", "complexity": "low|medium|high", "requires_skill": true/false, "skills_needed": [], "execution_steps": ["step1", "step2"]}}"""

    response = call_claude(prompt)

    json_str = extract_json(response)
    try:
        plan = json.loads(json_str)
    except json.JSONDecodeError:
        logger.warning("Claude response was not valid JSON, wrapping raw response")
        plan = {
            "task_type": "unknown",
            "complexity": "medium",
            "requires_skill": False,
            "skills_needed": [],
            "execution_steps": ["Manual review needed — raw response saved in logs"],
            "_raw_response": response,
        }

    plan_path = PLANS_DIR / f"{task_name}_plan.json"
    plan_path.write_text(json.dumps(plan, indent=2), encoding="utf-8")
    logger.info(f"[2/5] Plan saved: {plan_path.name}")

    # ── Stage 3: Execute skills (with HITL check) ──
    skill_results = []
    skills_used = []
    needs_approval = plan.get("task_type", "") in SENSITIVE_TASK_TYPES

    if needs_approval:
        task_type = plan.get("task_type", "")
        logger.info(f"[3/5] Sensitive action detected ({task_type}) — creating approval request")

        if task_type in ("linkedin_post", "social_media_post"):
            # Use LinkedIn MCP server to create a proper draft with post content
            try:
                import linkedin_server

                post_content = plan.get("post_content", "")
                if not post_content:
                    # Generate post content via Claude
                    # Use original_content (user's actual prompt) if available
                    user_prompt = original_content if original_content else task_content
                    post_prompt = (
                        f"Write a LinkedIn post based on these instructions:\n\n"
                        f"{user_prompt}\n\n"
                        f"Company Rules:\n{handbook_content}\n\n"
                        f"Return ONLY the post text, no JSON, no markdown formatting, "
                        f"no code blocks. Follow the user's instructions exactly."
                    )
                    post_content = call_claude(post_prompt)

                linkedin_server.draft_linkedin_post(post_content)
                logger.info("[3/5] LinkedIn post draft created for approval")
            except Exception as e:
                logger.error(f"LinkedIn draft failed, falling back to generic approval: {e}")
                create_approval_request(task_name, plan)
        else:
            create_approval_request(task_name, plan)
    elif plan.get("requires_skill"):
        logger.info(f"[3/5] Executing skills: {plan.get('skills_needed', [])}")
        skill_results = run_skills(
            plan, task_name, original_filename, original_content
        )
        skills_used = [r.get("skill", "unknown") for r in skill_results]
    else:
        logger.info(f"[3/5] No skills required, skipping execution")

    # ── Stage 4: Save results to Logs ──
    logger.info(f"[4/5] Saving results to Logs")

    if skill_results:
        skill_output_path = LOGS_DIR / f"{task_name}_skill_output.md"
        skill_md = f"# Skill Output: {task_name}\n\n"
        for result in skill_results:
            sname = result.get("skill", "unknown")
            skill_md += f"## {sname}\n```json\n{json.dumps(result, indent=2)}\n```\n\n"
        skill_output_path.write_text(skill_md, encoding="utf-8")

    log_path = LOGS_DIR / f"{task_name}_log.md"
    status = "Pending Approval" if needs_approval else "Completed"
    log_content = f"""# Task Log: {task_name}

## Task Frontmatter
- Original file: {original_filename}
- Status: {status}
- Skills used: {', '.join(skills_used) if skills_used else 'none'}

## Execution Plan
```json
{json.dumps(plan, indent=2)}
```
"""
    log_path.write_text(log_content, encoding="utf-8")

    # ── Stage 5: Finalize ──
    logger.info(f"[5/5] Finalizing task: {task_name}")

    update_dashboard(task_name, plan, skills_used)

    done_path = DONE_DIR / task_path.name
    shutil.move(str(task_path), str(done_path))
    logger.info(f"[5/5] Task moved to Done: {task_name}")


def main():
    # Ensure directories exist
    for d in [NEEDS_ACTION_DIR, DONE_DIR, PLANS_DIR, LOGS_DIR, PENDING_APPROVAL_DIR]:
        d.mkdir(parents=True, exist_ok=True)

    logger.info(f"Orchestrator started — monitoring {NEEDS_ACTION_DIR}")

    processed = set()

    try:
        while True:
            for task_file in NEEDS_ACTION_DIR.glob("*.md"):
                if task_file.name in processed:
                    continue
                try:
                    process_task(task_file)
                    processed.add(task_file.name)
                except Exception as e:
                    logger.error(f"Failed to process {task_file.name}: {e}")
            time.sleep(2)
    except KeyboardInterrupt:
        logger.info("Orchestrator stopped.")


if __name__ == "__main__":
    main()
