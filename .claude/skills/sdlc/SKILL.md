---
description: "Full software development lifecycle. Trigger when the user describes a new feature, references a ticket, or says 'build', 'implement', or 'ship'. Also invocable explicitly as /sdlc."
---

# Skill: SDLC — Full Feature Lifecycle

Execute the complete development lifecycle for a feature: spec → tasks → test → build → smoke → review → commit.

---

## Phase 1: Spec

**Goal:** A complete, closed spec in `specs/<feature>.md`.

1. Check if a spec already exists in `specs/` for the described feature. If yes, read it and skip to Phase 2.
2. If no spec exists:
   - Use `specs/template.md` as the structural skeleton.
   - Ask the user clarifying questions — one decision at a time. For each question, recommend an answer and wait for agreement or override.
   - Fill in the spec section by section. Mark each decision `**Status:** CLOSED` as it's confirmed.
   - If a question can be answered from the codebase (existing patterns, conventions, data shapes), explore the code instead of asking.
   - Save the completed spec to `specs/<feature-name>.md`.
3. Confirm with the user: "Spec complete — proceed to task breakdown?"

---

## Phase 2: Tasks

**Goal:** A task list in `tasks.md` with testable slices.

1. Read the spec.
2. Decompose into implementation tasks, each sized to fit a single context window. Each task must:
   - Reference the spec file
   - Describe its scope, layers, and dependencies on other tasks
   - Include verification criteria (what tests must pass)
   - Have a `**Status:** NOT STARTED` marker
3. Include a dependency graph and recommended execution order.
4. Save/update `tasks.md`.
5. Confirm with the user: "Tasks defined — begin implementation?"

---

## Phase 3: Test & Build

**Goal:** All tasks implemented with passing tests.

For each task in dependency order (skip tasks already marked `DONE`):

### 3a. Test (tester persona)

Invoke the **tester** agent with:
- The task's scope and deliverables
- The spec's acceptance criteria for that task
- Instructions to write tests that fail until the builder implements correctly

Verify tests are collected successfully (they should fail with ImportError or AssertionError, not syntax errors).

### 3b. Build (builder persona)

Invoke the **builder** agent with:
- The failing test file path
- The spec and task deliverables
- Instruction to implement minimum code to make tests pass

The builder's `SubagentStop` hook will run pytest automatically. If tests fail, the builder must continue fixing until they pass.

### 3c. Update status

After tests pass, update the task's status in `tasks.md` to `**Status:** DONE`.

Continue to the next task.

---

## Phase 4: Smoke

**Goal:** The running application works end-to-end.

1. Invoke the `/smoke` skill.
2. If smoke test **passes**: proceed to Phase 5.
3. If smoke test **fails**:
   - Report the failure to the user with the screenshot.
   - Invoke the builder persona with the failure report and ask it to fix.
   - Re-run `/smoke`.
   - Loop up to 3 times. If still failing after 3 attempts, stop and ask the user for guidance.

---

## Phase 5: Review

**Goal:** Quality validation against the spec's acceptance criteria.

Determine which reviewer personas to spawn based on what changed:
- Python files under `locust/` (excluding `locust/webui/`) → **backend reviewer**
- Files under `locust/webui/src/` → **frontend reviewer**
- Any file touching user input, SQL, file paths, or auth → **security reviewer**

For each applicable reviewer:
1. Spawn the reviewer with the list of changed files and the spec reference.
2. Collect the report.

After all reviews complete:
- **Critical** findings → must fix before proceeding (loop back to builder)
- **Warning** findings → present to user, fix if they agree
- **Nit** findings → note for awareness, do not block

---

## Phase 6: Commit

**Goal:** Clean commit ready for PR.

1. Run `git status` and `git diff --stat` to summarize changes.
2. Draft a commit message:
   - One-line summary (imperative mood, under 70 chars)
   - Body: what changed and why, referencing the spec
   - Co-authored-by trailer
3. Present the commit message to the user for approval.
4. On approval: stage the relevant files and commit.
5. Do NOT push unless the user explicitly asks.

---

## Guardrails

- **Ask, don't assume.** If a design decision arises that the spec doesn't cover, pause and ask the user before proceeding.
- **One phase at a time.** Complete each phase before moving to the next. Report progress between phases.
- **Fail fast.** If a phase cannot complete (e.g., tests won't pass after 3 builder attempts), stop and present the situation to the user rather than spinning.
- **Incremental commits.** For multi-task features, offer to commit after each task passes (not just at the end). The user can accept or defer.
