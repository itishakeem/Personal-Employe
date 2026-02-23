---
name: summarize-text
description: Produce a structured summary of text content including key metrics, extracted key lines, and sentence-level analysis. Use when a task requires understanding the content of a text file or when the orchestrator plan includes summarize-text in skills_needed.
---

# Summarize Text

## When to Use
- When a task requires understanding the content of a text file
- When the orchestrator plan includes `summarize-text` in `skills_needed`
- When preparing a brief for the Dashboard or Logs

## Instructions
1. Read the original file content
2. Count total lines, words, and sentences
3. Extract up to 10 key non-empty lines
4. Identify the first sentence
5. Return structured output as JSON:

```json
{
  "skill": "summarize-text",
  "filename": "<name>",
  "total_lines": 0,
  "total_words": 0,
  "total_sentences": 0,
  "key_lines": ["line1", "line2"],
  "first_sentence": "<first sentence>."
}
```

## Rules
- Never modify or delete the original file
- Only read files inside the vault
- Return structured JSON output, never free text
