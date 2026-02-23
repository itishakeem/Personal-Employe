---
name: update-dashboard
description: Update the vault Dashboard.md with current task status, skills used, and completion timestamp. Use after a task has been fully processed by the orchestrator at Stage 5 (Finalize).
---

# Update Dashboard

## When to Use
- After a task has been fully processed by the orchestrator
- When the orchestrator completes Stage 5 (Finalize)
- When task status needs to be reflected in the Dashboard

## Instructions
1. Read the current `vault/Dashboard.md`
2. Append a new entry with:
   - Task name
   - Task type
   - Skills used (comma-separated list, or "none")
   - Status: Completed
   - Completed at: UTC timestamp
3. Write the updated content back to `vault/Dashboard.md`

## Output Format
Append this markdown block to Dashboard.md:

```markdown
### <task_name>
- **Type:** <task_type>
- **Skills used:** <skills list>
- **Status:** Completed
- **Completed at:** <YYYY-MM-DD HH:MM:SS UTC>
```

## Rules
- Never overwrite existing Dashboard entries
- Always append, never replace
- Use UTC timestamps
