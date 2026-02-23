# linkedin_server.py
# Silver Tier - LinkedIn MCP Server
# Exposes LinkedIn posting actions as MCP-compatible tools.
# Uses LinkedIn API v2 for posting. Requires .env configuration.
#
# Setup:
#   1. Create app at https://www.linkedin.com/developers/
#   2. Request "Share on LinkedIn" (w_member_social) permission
#   3. Generate access token via OAuth2 flow
#   4. Add to .env:
#      LINKEDIN_ACCESS_TOKEN=your_token
#      LINKEDIN_PERSON_URN=urn:li:person:YOUR_ID

import os
import json
import logging
from datetime import datetime, timezone
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None

try:
    import requests
except ImportError:
    requests = None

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
LINKEDIN_ACCESS_TOKEN = os.getenv("LINKEDIN_ACCESS_TOKEN", "")
LINKEDIN_PERSON_URN = os.getenv("LINKEDIN_PERSON_URN", "")
LINKEDIN_API_URL = "https://api.linkedin.com/v2/ugcPosts"


def log_action(action_type, target, params, result):
    """Log every action for audit trail."""
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    log_entry = {
        "timestamp": timestamp,
        "action_type": action_type,
        "actor": "linkedin_mcp_server",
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


def draft_linkedin_post(content, visibility="PUBLIC"):
    """
    Draft a LinkedIn post — saves to Pending_Approval for HITL review.
    Does NOT post directly. Always requires human approval.
    """
    PENDING_APPROVAL_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    date_str = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    filename = f"LINKEDIN_POST_{date_str}.md"

    approval_content = f"""---
type: approval_request
action: social_media_post
platform: linkedin
visibility: {visibility}
created: {timestamp}
status: pending
---

## LinkedIn Post Draft

{content}

---

## Post Details
- **Platform:** LinkedIn
- **Visibility:** {visibility}
- **Created:** {timestamp}

## To Approve
Move this file to `vault/Approved/` folder.

## To Reject
Move this file to `vault/Rejected/` folder.
"""
    filepath = PENDING_APPROVAL_DIR / filename
    filepath.write_text(approval_content, encoding="utf-8")

    log_action(
        "linkedin_draft",
        "linkedin_feed",
        {"content_length": len(content), "visibility": visibility},
        "draft_saved",
    )
    logger.info(f"LinkedIn post draft saved for approval: {filename}")

    return {"status": "draft_saved", "approval_file": filename}


def post_to_linkedin(content, visibility="PUBLIC"):
    """
    Post to LinkedIn via API. Only called after human approval.
    Respects DRY_RUN mode.
    """
    if DRY_RUN:
        logger.info(f"[DRY RUN] Would post to LinkedIn: {content[:80]}...")
        log_action(
            "linkedin_post",
            "linkedin_feed",
            {"content_length": len(content)},
            "dry_run",
        )
        return {"status": "dry_run", "content_preview": content[:100]}

    if not LINKEDIN_ACCESS_TOKEN or not LINKEDIN_PERSON_URN:
        logger.error("LinkedIn credentials not configured in .env")
        log_action(
            "linkedin_post",
            "linkedin_feed",
            {"content_length": len(content)},
            "error_no_credentials",
        )
        return {
            "status": "error",
            "message": "LinkedIn credentials not configured. "
            "Set LINKEDIN_ACCESS_TOKEN and LINKEDIN_PERSON_URN in .env",
        }

    if not requests:
        logger.error("requests library not installed (pip install requests)")
        log_action(
            "linkedin_post",
            "linkedin_feed",
            {"content_length": len(content)},
            "error_no_requests_lib",
        )
        return {"status": "error", "message": "requests library not installed"}

    # LinkedIn API v2 UGC Post format
    post_data = {
        "author": LINKEDIN_PERSON_URN,
        "lifecycleState": "PUBLISHED",
        "specificContent": {
            "com.linkedin.ugc.ShareContent": {
                "shareCommentary": {"text": content},
                "shareMediaCategory": "NONE",
            }
        },
        "visibility": {
            "com.linkedin.ugc.MemberNetworkVisibility": visibility
        },
    }

    headers = {
        "Authorization": f"Bearer {LINKEDIN_ACCESS_TOKEN}",
        "Content-Type": "application/json",
        "X-Restli-Protocol-Version": "2.0.0",
    }

    try:
        response = requests.post(
            LINKEDIN_API_URL,
            headers=headers,
            json=post_data,
            timeout=30,
        )
        response.raise_for_status()

        log_action(
            "linkedin_post",
            "linkedin_feed",
            {"content_length": len(content)},
            "success",
        )
        logger.info("LinkedIn post published successfully")
        return {
            "status": "posted",
            "content_preview": content[:100],
            "response_code": response.status_code,
        }

    except Exception as e:
        log_action(
            "linkedin_post",
            "linkedin_feed",
            {"content_length": len(content)},
            f"error: {e}",
        )
        logger.error(f"Failed to post to LinkedIn: {e}")
        return {"status": "error", "message": str(e)}


# MCP-compatible tool definitions
TOOLS = {
    "draft_linkedin_post": {
        "description": "Draft a LinkedIn post and save for human approval",
        "parameters": {
            "content": "The text content of the LinkedIn post",
            "visibility": "Post visibility: PUBLIC or CONNECTIONS (default: PUBLIC)",
        },
        "function": draft_linkedin_post,
    },
    "post_to_linkedin": {
        "description": "Post to LinkedIn after human approval",
        "parameters": {
            "content": "The text content of the LinkedIn post",
            "visibility": "Post visibility: PUBLIC or CONNECTIONS (default: PUBLIC)",
        },
        "function": post_to_linkedin,
    },
}


def handle_request(tool_name, params):
    """Handle an MCP tool invocation."""
    if tool_name not in TOOLS:
        return {"error": f"Unknown tool: {tool_name}"}

    func = TOOLS[tool_name]["function"]
    return func(**params)


if __name__ == "__main__":
    logger.info(f"LinkedIn MCP Server ready (DRY_RUN={DRY_RUN})")
    logger.info(f"Available tools: {list(TOOLS.keys())}")
    logger.info(
        f"Credentials configured: "
        f"{'Yes' if LINKEDIN_ACCESS_TOKEN else 'No'}"
    )

    # Example: draft a post
    result = draft_linkedin_post(
        content=(
            "Excited to share our latest AI automation solutions! "
            "We help businesses save 85% on operational costs "
            "with intelligent digital employees. "
            "#AI #Automation #DigitalTransformation"
        )
    )
    logger.info(f"Draft result: {result}")
