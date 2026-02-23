---
name: analyze-file
description: Analyze a file dropped into the vault Inbox and return structured metadata including file type, size metrics, and a content preview. Use when a new file appears in vault/Inbox/ or when the orchestrator plan includes analyze-file in skills_needed.
---

# Analyze File

## When to Use
- When a new file appears in `vault/Inbox/`
- When a task requires understanding what a file contains before taking action
- When the orchestrator plan includes `analyze-file` in `skills_needed`

## Instructions
1. Read the original file from `vault/Inbox/<original_filename>`
2. Determine the file type from its extension
3. Count lines, words, and characters
4. Extract a preview (first 200 characters)
5. Return structured output as JSON:

```json
{
  "skill": "analyze-file",
  "filename": "<name>",
  "file_type": "plain_text|markdown|python_script|json_data|...",
  "extension": ".<ext>",
  "line_count": 0,
  "word_count": 0,
  "char_count": 0,
  "is_empty": false,
  "preview": "<first 200 chars>"
}
```

## Rules
- Never modify or delete the original file
- Only read files inside the vault
- Return structured JSON output, never free text
