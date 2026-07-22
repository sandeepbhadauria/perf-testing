# Persistent Test History

## Overview

Automatic storage of every completed test run in a local SQLite database, with a web UI for browsing past runs and comparing performance across runs. Gives teams a zero-config answer to "is this build faster or slower than last week?"

## Design Decisions

### Storage Backend

**Status:** CLOSED

**SQLite** (`locust_history.db` file).

- Zero-dependency (Python stdlib `sqlite3`)
- Handles thousands of runs with negligible disk/perf impact
- Portable single file

### Database Location

**Status:** CLOSED

- **Default:** Current working directory (where `locust` is invoked)
- **Override:** `--history-db <path>`

### Data Stored Per Run

**Status:** CLOSED

**Level 2: Summary + per-endpoint stats** (no time-series).

#### Run Summary Table (`runs`)

| Field | Type | Description |
|-------|------|-------------|
| id | INTEGER PK | Auto-increment |
| run_id | TEXT UNIQUE | UUID for the run |
| start_time | REAL | Unix timestamp |
| end_time | REAL | Unix timestamp |
| duration_sec | REAL | End - start |
| locustfile | TEXT | Path to the locustfile |
| host | TEXT | Target host URL |
| peak_users | INTEGER | Maximum concurrent users |
| total_requests | INTEGER | Total request count |
| total_failures | INTEGER | Total failure count |
| failure_pct | REAL | Failure percentage |
| avg_response_time | REAL | Milliseconds |
| p50_response_time | REAL | Milliseconds |
| p95_response_time | REAL | Milliseconds |
| p99_response_time | REAL | Milliseconds |
| peak_rps | REAL | Peak requests per second |
| label | TEXT | Optional user-provided label |
| tags | TEXT | Comma-separated tags |

#### Per-Endpoint Stats Table (`endpoint_stats`)

| Field | Type | Description |
|-------|------|-------------|
| id | INTEGER PK | Auto-increment |
| run_id | TEXT FK | References runs.run_id |
| method | TEXT | HTTP method (GET, POST, etc.) |
| name | TEXT | Endpoint name/path |
| num_requests | INTEGER | Request count |
| num_failures | INTEGER | Failure count |
| failure_pct | REAL | Failure percentage |
| avg_response_time | REAL | Milliseconds |
| min_response_time | REAL | Milliseconds |
| max_response_time | REAL | Milliseconds |
| median_response_time | REAL | Milliseconds (p50) |
| p95_response_time | REAL | Milliseconds |
| p99_response_time | REAL | Milliseconds |
| avg_rps | REAL | Average requests/sec |
| avg_content_length | REAL | Average response body size |

### Save Trigger

**Status:** CLOSED

- **Auto-save** on every test stop (runner transitions to `stopped` state)
- **Opt-out:** `--no-history` flag disables saving
- **Minimum duration:** Runs shorter than **20 seconds** are silently skipped (configurable via `--history-min-duration`)

### Run Identification & Metadata

**Status:** CLOSED

Each run stores:
- **Auto-generated:** UUID, timestamp, locustfile path, target host, duration, peak users, aggregate stats
- **Optional label:** Free-text description (e.g. "after DB index fix")
- **Optional tags:** List of tags for filtering/grouping (e.g. `baseline`, `v2.3`, `ci`)

### Tags

**Status:** CLOSED

Tags can be managed via:
- **CLI at launch:** `--history-tags baseline,v2.3` — applied when the run is saved
- **UI after the fact:** Add/edit/remove tags on any run from the History tab

### Retention Policy

**Status:** CLOSED

- **No automatic pruning** — all runs are kept indefinitely
- **Manual delete from UI** — users can select and delete runs from the History tab
- Estimated storage: ~15 KB per run with 100 endpoints; 1000 runs with 100 endpoints = ~15 MB

## Web UI

### History Tab

**Status:** CLOSED

A new top-level tab alongside Stats, Charts, Failures, etc.

#### Run List Table

Sortable and filterable table with columns:

| Column | Example |
|--------|---------|
| Date/Time | 2026-07-21 14:32 |
| Label | "after DB index fix" |
| Tags | `baseline`, `v2.3` |
| Host | http://localhost:8080 |
| Duration | 5m 30s |
| Peak Users | 100 |
| Total Requests | 12,450 |
| Failure % | 2.1% |
| Avg Response Time | 234 ms |
| P95 Response Time | 890 ms |
| Peak RPS | 420 |

Plus a checkbox column for selecting runs to compare or delete.

### Comparison View

**Status:** CLOSED

**Side-by-side table** — select two runs to compare:

- **Rows:** One per endpoint (matched by method + name), plus an "Aggregated" row at top
- **Columns per run:** Requests, Failure %, Avg RT, P50, P95, P99, RPS
- **Delta column:** Absolute change and percentage between the two runs
  - Color-coded: green = improvement, red = regression
  - Response times: lower is green
  - RPS: higher is green
  - Failure %: lower is green
- **Missing endpoints:** Shown with "N/A" for the side where the endpoint doesn't exist

## CLI Access

### `locust --history`

**Status:** CLOSED

Prints a formatted table of recent runs to stdout.

- Default: shows most recent 20 runs
- Respects `--history-db` for custom DB location
- Machine-readable output: `locust --history --json`

## CLI Flags Summary

| Flag | Default | Description |
|------|---------|-------------|
| `--no-history` | false | Disable auto-saving runs |
| `--history-db <path>` | `./locust_history.db` | Path to SQLite database |
| `--history-label <text>` | none | Label for this run |
| `--history-tags <csv>` | none | Comma-separated tags |
| `--history-min-duration <sec>` | 20 | Minimum run duration to save |
| `--history` | — | List past runs and exit |
| `--json` | false | Output `--history` list as JSON |

## Integration Points

### Python Backend

- Hook into `test_stop` event in `locust/event.py` to trigger save
- New module `locust/history.py` — DB schema, read/write operations
- New Flask endpoints:
  - `GET /history/runs` — list runs (with pagination, filtering)
  - `GET /history/runs/<run_id>` — single run detail with endpoint stats
  - `GET /history/compare?run1=<id>&run2=<id>` — comparison data
  - `DELETE /history/runs/<run_id>` — delete a run
  - `PATCH /history/runs/<run_id>` — update label/tags

### React Frontend

- New `History` tab component
- Run list table with sort/filter controls
- Comparison view component
- Tag editor component (inline editing)
- Delete confirmation modal
