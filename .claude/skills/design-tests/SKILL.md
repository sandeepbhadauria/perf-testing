# Skill: Design Tests from a Spec

Given a spec with acceptance criteria, scope a test suite by identifying what to verify across four categories. Focus on *what* to test and *why*, not framework mechanics.

---

## 1. Interface Contracts

**What to look for:** The shape of data crossing a boundary — function signatures, return types, JSON response bodies, database row layouts. A contract test asserts that the producer's output matches what the consumer expects.

**Scoping rule:** One contract test per boundary where two tasks (or two layers) exchange data. If the spec defines a schema or a response shape, that *is* the contract.

**Locust example:**
`save_run()` accepts a dict whose keys must match the `runs` table columns in the spec. The Flask endpoint `GET /history/runs` returns JSON whose shape the React frontend deserializes. Each of those is a contract: test that the dict keys are exactly right, test that the JSON includes every field the component reads.

**What NOT to contract-test:** Internal helper functions consumed only within the same module — they change freely as long as the outer contract holds.

---

## 2. Invariants

**What to look for:** Conditions that must *always* be true regardless of input or timing. The spec often states these as "always", "never", "exactly once", or via constraints like UNIQUE, NOT NULL, FK relationships.

**Scoping rule:** One test per invariant. Express it as a property that holds across multiple scenarios, not a single happy-path assertion.

**Locust example:**
- `run_id` is UNIQUE — saving two runs must never produce a collision.
- `endpoint_stats.run_id` FK references `runs.run_id` — no orphan endpoint rows can exist after a delete.
- Runs shorter than `--history-min-duration` are *never* persisted, regardless of how the stop was triggered (graceful, Ctrl-C, exception).
- The "Aggregated" row is *always* first in comparison output, regardless of sort order applied to endpoint rows.

---

## 3. Error Boundaries

**What to look for:** Points where the system meets uncontrolled input or unreliable dependencies. The spec may not enumerate errors explicitly — infer them from the integration surface: user-provided strings, file paths, missing resources, concurrent access.

**Scoping rule:** For each boundary, test: (a) graceful degradation when the dependency is absent, (b) rejection of malformed input without corruption, (c) no partial state left behind on failure.

**Locust example:**
- DB file path is user-provided (`--history-db`) — test with a non-writable path, a path to a directory, and a path whose parent doesn't exist.
- `GET /history/runs` when the DB file doesn't exist yet — should return `[]`, not 500.
- `DELETE /history/runs/<id>` with a nonexistent ID — should return 404, not crash.
- `save_run()` interrupted mid-write (e.g., disk full) — no half-inserted run should remain (transaction semantics).
- `--history-tags` with commas, spaces, unicode, empty string — tags column stores them without data loss or injection.

---

## 4. Integration Seams

**What to look for:** The moments where separately-built pieces connect at runtime. Unlike contracts (which test data shape), seam tests verify that the *trigger* fires, the *wiring* is correct, and the *lifecycle* order holds.

**Scoping rule:** One test per seam — confirm the event/hook/route registration exists and fires under the expected condition. Keep these thin: assert the call happened with roughly correct args, don't re-verify the callee's logic (that's covered by contract + invariant tests on the callee).

**Locust example:**
- The `test_stop` event listener is registered when `--no-history` is absent — fire the event, assert `save_run` was called.
- The `test_stop` event listener is *not* registered when `--no-history` is set — fire the event, assert nothing was called.
- The `--history` flag short-circuits `main.py` before the runner or web server starts — assert neither is instantiated.
- The History tab component mounts and calls `GET /history/runs` on render — assert the fetch fires (not that the data is correct; that's the contract test).
- The "Compare" button passes exactly two selected `run_id` values to `GET /history/compare` — assert the URL params, not the response rendering.

---

## How to Apply

When handed a task from `tasks.md`:

1. Read the task's **Deliverables** and **Verification** sections.
2. For each deliverable, classify which category it falls into (most will be contracts or invariants).
3. Check whether the task's verification list covers all four categories. If a category has zero coverage, look at the spec for implicit requirements — error boundaries and integration seams are most often missing.
4. Write one test description per item: state the boundary/invariant/error/seam, the scenario, and the expected outcome. Do not prescribe implementation.
