# Plan Task Skill

## Description
Given a task file and its original content, generate a structured JSON execution plan that determines what type of task it is, its complexity, and what skills and steps are needed.

## When to Use
- When a new task file appears in `vault/Needs_Action/`
- As Stage 2 of the orchestrator pipeline
- Before any skill execution happens

## Instructions
1. Read the task file frontmatter (type, original_filename, status, created_at)
2. Read the original file from `vault/Inbox/<original_filename>`
3. Read `vault/Company_Handbook.md` for rules
4. Analyze the content and determine the execution plan
5. Return ONLY a valid JSON object:

```json
{
  "task_type": "email_draft|meeting_schedule|file_summary|research|budget_review|other",
  "complexity": "low|medium|high",
  "requires_skill": true,
  "skills_needed": ["analyze_file", "summarize_text"],
  "execution_steps": ["step 1", "step 2"]
}
```

## Available Skills
- `analyze_file` — Analyze file metadata and content structure
- `summarize_text` — Summarize text content with key metrics
- `update_ui` — Update the vault Dashboard with task status

## Rules
- Always return valid JSON, no markdown or explanation
- Only reference skills that exist in the registry
- Follow Company_Handbook.md rules
- Plans are saved to `vault/Plans/<taskname>_plan.json`
