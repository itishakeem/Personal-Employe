---
name: approval-workflow
description: Handle human-in-the-loop approval for sensitive actions like sending emails, making payments, or posting to social media. Creates an approval request file in vault/Pending_Approval/ and waits for human review before execution.
---

# Approval Workflow

## When to Use
- When an action involves sending emails to new contacts
- When a payment or financial action is required
- When posting to social media
- When any action is flagged as sensitive in Company_Handbook.md

## Instructions
1. Create an approval request file in `vault/Pending_Approval/`:

```markdown
---
type: approval_request
action: <action_type>
target: <recipient or target>
reason: <why this action is needed>
created: <ISO timestamp>
status: pending
---

## Action Details
<describe what will happen if approved>

## To Approve
Move this file to vault/Approved/ folder.

## To Reject
Move this file to vault/Rejected/ folder.
```

2. Do NOT execute the action until the file appears in `vault/Approved/`
3. Log the approval request in `vault/Logs/`

## Rules
- Never auto-approve sensitive actions
- Always require human to move the file
- Log both approvals and rejections
- Never delete approval request files
