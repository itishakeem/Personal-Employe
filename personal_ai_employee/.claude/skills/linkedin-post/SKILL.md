---
name: linkedin-post
description: Generate professional LinkedIn posts for business promotion and sales generation. Use when a task requires creating LinkedIn content, social media posting, or business promotion on LinkedIn.
---

# LinkedIn Post

## When to Use
- When a task file has type `linkedin_post` or `social_media_post`
- When the orchestrator plan requires LinkedIn content generation
- When business promotion or sales-focused social media content is needed

## Instructions
1. Read the task file for any specific topic or content brief
2. Read `vault/Company_Handbook.md` for tone and communication rules
3. Generate a professional LinkedIn post that:
   - Is under 1300 characters (LinkedIn optimal length)
   - Has a compelling hook in the first line
   - Focuses on generating sales or attracting clients
   - Includes a clear call-to-action
   - Uses 3-5 relevant hashtags
   - Has a professional but engaging tone
4. The post will be routed through HITL approval before publishing

## Output Format
Return a JSON object:

```json
{
  "task_type": "social_media_post",
  "platform": "linkedin",
  "complexity": "low",
  "requires_skill": false,
  "skills_needed": [],
  "execution_steps": [
    "Generate LinkedIn post content",
    "Create approval request for social_media_post",
    "Wait for human approval before posting"
  ],
  "post_content": "<the generated LinkedIn post text>"
}
```

## Rules
- All LinkedIn posts MUST go through HITL approval (social_media_post is sensitive)
- Never auto-post without human review
- Keep content professional and aligned with Company_Handbook.md
- Follow Company_Handbook.md communication rules
