from __future__ import annotations

import sqlite3
import threading
import uuid


# Column definitions matching the spec schema (excluding auto-managed 'id' and 'run_id' for runs)
_RUNS_COLUMNS = (
    "start_time",
    "end_time",
    "duration_sec",
    "locustfile",
    "host",
    "peak_users",
    "total_requests",
    "total_failures",
    "failure_pct",
    "avg_response_time",
    "p50_response_time",
    "p95_response_time",
    "p99_response_time",
    "peak_rps",
    "label",
    "tags",
)

_ENDPOINT_STATS_COLUMNS = (
    "method",
    "name",
    "num_requests",
    "num_failures",
    "failure_pct",
    "avg_response_time",
    "min_response_time",
    "max_response_time",
    "median_response_time",
    "p95_response_time",
    "p99_response_time",
    "avg_rps",
    "avg_content_length",
)


class HistoryDB:
    def __init__(self, db_path: str) -> None:
        self.db_path = db_path
        self._lock = threading.Lock()

    def init_db(self) -> None:
        with self._lock:
            conn = sqlite3.connect(self.db_path)
            try:
                conn.execute("PRAGMA foreign_keys = ON")
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS runs (
                        id INTEGER PRIMARY KEY,
                        run_id TEXT UNIQUE,
                        start_time REAL,
                        end_time REAL,
                        duration_sec REAL,
                        locustfile TEXT,
                        host TEXT,
                        peak_users INTEGER,
                        total_requests INTEGER,
                        total_failures INTEGER,
                        failure_pct REAL,
                        avg_response_time REAL,
                        p50_response_time REAL,
                        p95_response_time REAL,
                        p99_response_time REAL,
                        peak_rps REAL,
                        label TEXT,
                        tags TEXT
                    )
                """)
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS endpoint_stats (
                        id INTEGER PRIMARY KEY,
                        run_id TEXT,
                        method TEXT,
                        name TEXT,
                        num_requests INTEGER,
                        num_failures INTEGER,
                        failure_pct REAL,
                        avg_response_time REAL,
                        min_response_time REAL,
                        max_response_time REAL,
                        median_response_time REAL,
                        p95_response_time REAL,
                        p99_response_time REAL,
                        avg_rps REAL,
                        avg_content_length REAL,
                        FOREIGN KEY (run_id) REFERENCES runs(run_id)
                    )
                """)
                conn.commit()
            finally:
                conn.close()

    def save_run(self, run_summary: dict, endpoint_stats: list[dict]) -> str:
        run_id = str(uuid.uuid4())

        # Extract values for run insert (only known columns)
        run_values = [run_id] + [run_summary[col] for col in _RUNS_COLUMNS]
        run_placeholders = ", ".join(["?"] * (len(_RUNS_COLUMNS) + 1))
        run_columns = "run_id, " + ", ".join(_RUNS_COLUMNS)

        # Pre-extract all endpoint values before touching the DB to fail fast on missing keys
        endpoint_rows = []
        for ep in endpoint_stats:
            ep_values = [run_id] + [ep[col] for col in _ENDPOINT_STATS_COLUMNS]
            endpoint_rows.append(ep_values)

        ep_placeholders = ", ".join(["?"] * (len(_ENDPOINT_STATS_COLUMNS) + 1))
        ep_columns = "run_id, " + ", ".join(_ENDPOINT_STATS_COLUMNS)

        with self._lock:
            conn = sqlite3.connect(self.db_path)
            try:
                conn.execute("PRAGMA foreign_keys = ON")
                conn.execute(f"INSERT INTO runs ({run_columns}) VALUES ({run_placeholders})", run_values)
                for ep_values in endpoint_rows:
                    conn.execute(f"INSERT INTO endpoint_stats ({ep_columns}) VALUES ({ep_placeholders})", ep_values)
                conn.commit()
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()

        return run_id

    def list_runs(
        self,
        limit: int = 20,
        offset: int = 0,
        filter_tags: str | None = None,
        filter_host: str | None = None,
    ) -> list[dict]:
        query = "SELECT run_id, " + ", ".join(_RUNS_COLUMNS) + " FROM runs"
        conditions: list[str] = []
        params: list[object] = []

        if filter_tags is not None:
            conditions.append("tags LIKE ?")
            params.append(f"%{filter_tags}%")

        if filter_host is not None:
            conditions.append("host = ?")
            params.append(filter_host)

        if conditions:
            query += " WHERE " + " AND ".join(conditions)

        query += " ORDER BY start_time DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        with self._lock:
            conn = sqlite3.connect(self.db_path)
            try:
                conn.row_factory = sqlite3.Row
                cursor = conn.execute(query, params)
                rows = cursor.fetchall()
                return [dict(row) for row in rows]
            finally:
                conn.close()
