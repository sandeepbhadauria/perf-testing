# Implementation Tasks — Persistent Test History

Spec: [`specs/history.md`](specs/history.md)

---

## Task 1: Database Module — Schema & Write

**Status:** DONE

**Scope:** Create `locust/history.py` with SQLite schema initialization and the write path (saving a completed run).

**Layer(s):** Python backend (new module)

**Dependencies:** None — this is the foundation.

**Deliverables:**
- `locust/history.py` containing:
  - `HistoryDB` class (or equivalent) that accepts a DB path
  - `init_db()` — creates `runs` and `endpoint_stats` tables per spec schema (idempotent, uses `CREATE TABLE IF NOT EXISTS`)
  - `save_run(run_summary: dict, endpoint_stats: list[dict]) -> str` — inserts one run + its endpoint rows, returns `run_id` (UUID)
- Schema matches spec tables exactly (field names, types, constraints, FK relationship)
- Thread-safe: connection created per call or uses `check_same_thread=False` with a lock

**Verification:**
- Unit test: call `save_run()` with known data, then raw-SQL query the DB to assert all fields persisted correctly
- Unit test: calling `init_db()` twice does not error or duplicate tables
- Unit test: `save_run()` generates a unique UUID `run_id` each call
- Contract: `save_run` input dict keys match the column names in spec §"Run Summary Table" and §"Per-Endpoint Stats Table"

---

## Task 2: Database Module — Read, Query & Delete

**Status:** NOT STARTED

**Scope:** Add read operations to `locust/history.py`: listing runs, fetching a single run with endpoint stats, comparison data, and deletion.

**Layer(s):** Python backend (`locust/history.py`)

**Dependencies:** Task 1 (schema + write must exist to test reads)

**Deliverables:**
- `list_runs(limit, offset, filter_tags, filter_host) -> list[dict]` — returns run summaries, most-recent-first
- `get_run(run_id) -> dict | None` — single run with nested `endpoint_stats` list
- `get_comparison(run_id_1, run_id_2) -> dict` — both runs' endpoint stats keyed by (method, name) for side-by-side rendering
- `delete_run(run_id) -> bool` — deletes run + cascade endpoint_stats, returns whether it existed
- `update_run(run_id, label=None, tags=None) -> bool` — patches label/tags

**Verification:**
- Unit test: `list_runs` returns rows in descending `start_time` order, respects `limit`/`offset`
- Unit test: `list_runs` filters by tag substring and host
- Unit test: `get_run` returns `None` for nonexistent ID
- Unit test: `get_comparison` returns matched endpoints by (method, name), with `None` for endpoints only in one run
- Unit test: `delete_run` removes both `runs` and `endpoint_stats` rows
- Unit test: `update_run` changes label/tags without touching other fields
- Contract: return shapes match what Flask endpoints (Task 4) will serialize to JSON

---

## Task 3: CLI Flags & Event Hook

**Status:** NOT STARTED

**Scope:** Register CLI flags and wire the `test_stop` event to auto-save runs.

**Layer(s):** Python backend (`locust/argument_parser.py`, `locust/main.py`, event system)

**Dependencies:** Task 1 (needs `save_run` to call)

**Deliverables:**
- New CLI flags in argument parser:
  - `--no-history` (store_true, default False)
  - `--history-db` (default `./locust_history.db`)
  - `--history-label` (default None)
  - `--history-tags` (default None, comma-separated string)
  - `--history-min-duration` (default 20, integer seconds)
  - `--history` (store_true, default False) — list past runs and exit
  - `--json` (store_true, default False) — output `--history` list as JSON
- On `test_stop` event (when `--no-history` is not set):
  - Check `duration >= history_min_duration`; skip silently if under threshold
  - Collect run summary from `Environment.runner` and `RequestStats`
  - Collect per-endpoint stats from `RequestStats.entries`
  - Call `save_run(...)` with label and tags from CLI flags
- Log message on successful save (INFO level): "Run saved to history (run_id: ...)"

**Verification:**
- Unit test: with `--no-history`, no DB file is created and no save occurs
- Unit test: a run shorter than `--history-min-duration` is not saved
- Unit test: a run at or above the threshold IS saved with correct data
- Unit test: `--history-label` and `--history-tags` values appear in the saved run
- Integration test: start a LocalRunner, run briefly (>20s or lower threshold for test), stop, assert DB contains the run
- Contract: the dict passed to `save_run` is assembled from `StatsEntry.serialize()` / `StatsEntry.get_response_time_percentile()` — verify field mapping against spec schema

---

## Task 4: Flask API Endpoints

**Status:** NOT STARTED

**Scope:** Add REST endpoints under `/history/` for the frontend to consume.

**Layer(s):** Python backend (`locust/web.py` or new `locust/history_routes.py` blueprint)

**Dependencies:** Task 2 (read/query/delete functions)

**Deliverables:**
- `GET /history/runs` — query params: `limit`, `offset`, `tags`, `host` → JSON array of run summaries
- `GET /history/runs/<run_id>` — JSON object with run summary + `endpoint_stats` array
- `GET /history/compare?run1=<id>&run2=<id>` — JSON with both runs' stats and computed deltas
- `DELETE /history/runs/<run_id>` — 204 on success, 404 if not found
- `PATCH /history/runs/<run_id>` — JSON body `{label?, tags?}` → updated run, 404 if not found
- All endpoints return appropriate HTTP status codes and JSON error bodies

**Verification:**
- Unit test per endpoint using Flask test client (no real DB — mock `HistoryDB` methods)
- Unit test: `GET /history/runs` with no DB file returns empty list (not 500)
- Unit test: `DELETE` returns 404 for unknown ID
- Unit test: `PATCH` with invalid run_id returns 404
- Unit test: `GET /history/compare` with mismatched IDs returns 404
- Contract: response JSON shapes match what the React frontend (Tasks 5-6) will consume — document as TypeScript interfaces in a shared types file or in the task description

---

## Task 5: Frontend — History Tab (Run List)

**Status:** NOT STARTED

**Scope:** New React tab showing the sortable/filterable run list table.

**Layer(s):** React frontend (`locust/webui/src/`)

**Dependencies:** Task 4 (API endpoints to fetch from)

**Deliverables:**
- New route/tab "History" in the tab bar (alongside Stats, Charts, Failures, etc.)
- `HistoryTab` component fetching `GET /history/runs`
- Sortable table with columns per spec: Date/Time, Label, Tags, Host, Duration, Peak Users, Total Requests, Failure %, Avg Response Time, P95 Response Time, Peak RPS
- Checkbox column for multi-select (used by comparison + delete)
- "Delete Selected" button with confirmation modal
- Tag inline editing (calls `PATCH /history/runs/<id>`)
- "Compare" button (enabled when exactly 2 runs selected) — navigates to comparison view (Task 6 placeholder)

**Verification:**
- Component renders with mock API data (unit test with MSW or similar)
- Sorting toggles column order correctly
- Selecting 2 rows enables Compare button; selecting != 2 disables it
- Delete calls the correct API endpoint and removes the row from the table
- Tag edit calls PATCH and updates display
- Visual: tab appears in correct position, table is readable, columns match spec §"Run List Table"

---

## Task 6: Frontend — Comparison View

**Status:** NOT STARTED

**Scope:** Side-by-side comparison table for two selected runs.

**Layer(s):** React frontend (`locust/webui/src/`)

**Dependencies:** Task 4 (compare endpoint), Task 5 (navigation from History tab)

**Deliverables:**
- `ComparisonView` component fetching `GET /history/compare?run1=...&run2=...`
- Layout per spec §"Comparison View":
  - Header showing both runs' metadata (date, label, host, peak users)
  - Table rows: one per endpoint (matched by method + name), plus "Aggregated" row at top
  - Columns per run: Requests, Failure %, Avg RT, P50, P95, P99, RPS
  - Delta column: absolute change + percentage, color-coded (green=improvement, red=regression)
  - Missing endpoints show "N/A" on the side where absent
- Back button to return to run list

**Verification:**
- Component renders correctly with mock comparison data
- Delta colors: response time decrease → green, increase → red
- Delta colors: RPS increase → green, decrease → red
- Delta colors: failure % decrease → green, increase → red
- Endpoints only in one run show "N/A" in the other's columns
- Aggregated row is always first regardless of sort

---

## Task 7: CLI List Command (`--history`)

**Status:** NOT STARTED

**Scope:** When `--history` is passed, print a formatted table of recent runs and exit (no web server, no test execution).

**Layer(s):** Python backend (`locust/main.py`, `locust/history.py`)

**Dependencies:** Task 2 (read functions), Task 3 (CLI flag registration)

**Deliverables:**
- In `main.py`, detect `--history` flag early (before runner/web setup) and branch to list mode
- Call `list_runs(limit=20)` from the configured `--history-db` path
- Print formatted table to stdout (columns: Date, Label, Host, Duration, Requests, Fail%, P95, RPS)
- With `--json` flag: output JSON array instead of table
- Exit with code 0 after printing (do not start locust)
- If DB file doesn't exist: print "No history found." and exit 0

**Verification:**
- Unit test: `--history` with a populated DB prints expected table format
- Unit test: `--history --json` outputs valid JSON matching `list_runs` return shape
- Unit test: `--history` with no DB file prints "No history found." (not a traceback)
- Unit test: `--history` does NOT start the web server or runner

---

## Dependency Graph

```
Task 1 (DB write)
  ├── Task 2 (DB read/query/delete)
  │     ├── Task 4 (Flask API)
  │     │     ├── Task 5 (Frontend: History tab)
  │     │     │     └── Task 6 (Frontend: Comparison view)
  │     │     └── Task 6 (Frontend: Comparison view)
  │     └── Task 7 (CLI list)
  └── Task 3 (CLI flags + event hook)
        └── Task 7 (CLI list)
```

**Recommended order:** 1 → 2 + 3 (parallel) → 4 → 5 + 7 (parallel) → 6

---

## Notes for Testers

- Each task's "Contract" items define the interface shape that downstream tasks depend on. Write contract tests for these interfaces _before_ the builder implements, so the builder has a failing test to pass.
- Tasks 1–4 are pure Python and can be tested without a browser.
- Tasks 5–6 can be tested with mocked API responses (no backend needed).
- Task 3's integration test requires a brief locust run — use a minimal locustfile with a low user count and short duration (set `--history-min-duration 1` for testing).
