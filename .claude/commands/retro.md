---
name: retro
description: Review the current session for mistakes, wasted steps, and repeated patterns, then propose concrete improvements (CLAUDE.md gaps, docs gaps, skills candidates, automation candidates).
user_invocable: true
---

# Session Retrospective

Review the conversation history from this session. Analyze tool calls, errors, retries, and corrections to identify process failures and improvement opportunities.

## What to look for

1. **Wrong tool calls or tool misuse** — tools called with wrong arguments, called when a better alternative existed, or called without reading available context first (e.g., ignoring log output that already contained the answer).

2. **Excessive discovery / redundant reads** — reading files that weren't needed, grepping broadly when the answer was already in context, re-reading files already shown.

3. **Wrong assumptions** — about stack, structure, conventions, paths, ports, or tooling that led to wasted steps.

4. **Corrections** — what went wrong, why, and what the correct first action would have been.

5. **Repeated workflows** — multi-step sequences that are likely to recur in future sessions (setup, build, test, deploy patterns).

## Output format

For each finding, state:
- **What happened**: one sentence describing the mistake or waste
- **Root cause**: why it happened (missing context, wrong assumption, no pre-check)
- **Cost**: low / medium / high (in terms of wasted round-trips or user time)

Then propose improvements under these categories:

### 1. CLAUDE.md gap
Facts or conventions that should be documented so future sessions don't repeat the mistake. Provide the exact text to add and where.

### 2. Docs gap
Missing documentation in the project itself (README, inline comments, config files) that would prevent the issue.

### 3. Skills candidate
A repeatable workflow that should become a `/skill` — describe what it would do, its trigger, and rough steps.

### 4. Script/automation candidate
A shell script, Makefile target, or pre-flight check that eliminates a class of errors. Provide the script or command.

## Guidelines

- Be specific and actionable — vague observations like "could be more efficient" are not useful.
- Only report findings with real cost. A single extra file read that didn't slow anything down is not worth reporting.
- Prioritize findings by cost (high first).
- If the session was clean with no significant issues, say so briefly and skip the categories.
- Do NOT propose changes to code that was the subject of the user's task — only propose process/tooling improvements.
