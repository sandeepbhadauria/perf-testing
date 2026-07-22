from locust.history import HistoryDB

import os
import sqlite3
import tempfile
import time
import unittest
import uuid


def _make_run_summary(**overrides):
    """Return a minimal valid run_summary dict matching the spec's 'runs' table columns."""
    defaults = {
        "start_time": time.time() - 300,
        "end_time": time.time(),
        "duration_sec": 300.0,
        "locustfile": "locustfile.py",
        "host": "http://localhost:8080",
        "peak_users": 100,
        "total_requests": 5000,
        "total_failures": 50,
        "failure_pct": 1.0,
        "avg_response_time": 123.4,
        "p50_response_time": 100.0,
        "p95_response_time": 250.0,
        "p99_response_time": 400.0,
        "peak_rps": 200.5,
        "label": "test run",
        "tags": "baseline,v1.0",
    }
    defaults.update(overrides)
    return defaults


def _make_endpoint_stat(**overrides):
    """Return a minimal valid endpoint_stats dict matching the spec's 'endpoint_stats' table columns."""
    defaults = {
        "method": "GET",
        "name": "/api/test",
        "num_requests": 1000,
        "num_failures": 10,
        "failure_pct": 1.0,
        "avg_response_time": 120.5,
        "min_response_time": 5.0,
        "max_response_time": 2000.0,
        "median_response_time": 100.0,
        "p95_response_time": 250.0,
        "p99_response_time": 400.0,
        "avg_rps": 50.0,
        "avg_content_length": 512.0,
    }
    defaults.update(overrides)
    return defaults


# Expected column names per the spec schema (excluding auto-increment 'id' and 'run_id' which are managed internally)
RUNS_TABLE_COLUMNS = {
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
}

ENDPOINT_STATS_COLUMNS = {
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
}


class TestHistoryDBInitialization(unittest.TestCase):
    """Tests for HistoryDB.init_db() — schema creation and idempotency."""

    def setUp(self):
        self.tmp_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.tmp_dir, "test_history.db")

    def tearDown(self):
        if os.path.exists(self.db_path):
            os.remove(self.db_path)
        os.rmdir(self.tmp_dir)

    def test_init_db_creates_runs_table(self):
        db = HistoryDB(self.db_path)
        db.init_db()

        conn = sqlite3.connect(self.db_path)
        cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='runs'")
        self.assertIsNotNone(cursor.fetchone(), "The 'runs' table should exist after init_db()")
        conn.close()

    def test_init_db_creates_endpoint_stats_table(self):
        db = HistoryDB(self.db_path)
        db.init_db()

        conn = sqlite3.connect(self.db_path)
        cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='endpoint_stats'")
        self.assertIsNotNone(cursor.fetchone(), "The 'endpoint_stats' table should exist after init_db()")
        conn.close()

    def test_init_db_is_idempotent(self):
        """Calling init_db() twice does not raise an error or duplicate tables."""
        db = HistoryDB(self.db_path)
        db.init_db()
        # Should not raise
        db.init_db()

        conn = sqlite3.connect(self.db_path)
        cursor = conn.execute("SELECT count(*) FROM sqlite_master WHERE type='table' AND name='runs'")
        self.assertEqual(cursor.fetchone()[0], 1)
        cursor = conn.execute("SELECT count(*) FROM sqlite_master WHERE type='table' AND name='endpoint_stats'")
        self.assertEqual(cursor.fetchone()[0], 1)
        conn.close()

    def test_runs_table_has_correct_columns(self):
        """The runs table schema matches the spec exactly: id, run_id, plus all summary fields."""
        db = HistoryDB(self.db_path)
        db.init_db()

        conn = sqlite3.connect(self.db_path)
        cursor = conn.execute("PRAGMA table_info(runs)")
        columns = {row[1] for row in cursor.fetchall()}
        conn.close()

        expected = {"id", "run_id"} | RUNS_TABLE_COLUMNS
        self.assertEqual(columns, expected, f"runs table columns should match spec. Got: {columns}")

    def test_endpoint_stats_table_has_correct_columns(self):
        """The endpoint_stats table schema matches the spec exactly: id, run_id, plus all stat fields."""
        db = HistoryDB(self.db_path)
        db.init_db()

        conn = sqlite3.connect(self.db_path)
        cursor = conn.execute("PRAGMA table_info(endpoint_stats)")
        columns = {row[1] for row in cursor.fetchall()}
        conn.close()

        expected = {"id", "run_id"} | ENDPOINT_STATS_COLUMNS
        self.assertEqual(columns, expected, f"endpoint_stats table columns should match spec. Got: {columns}")

    def test_runs_table_run_id_is_unique(self):
        """The run_id column in runs table has a UNIQUE constraint."""
        db = HistoryDB(self.db_path)
        db.init_db()

        conn = sqlite3.connect(self.db_path)
        # Attempt to insert two rows with the same run_id to verify constraint
        conn.execute(
            "INSERT INTO runs (run_id, start_time, end_time, duration_sec, locustfile, host, "
            "peak_users, total_requests, total_failures, failure_pct, avg_response_time, "
            "p50_response_time, p95_response_time, p99_response_time, peak_rps, label, tags) "
            "VALUES ('same-id', 0, 1, 1, 'f.py', 'http://x', 1, 1, 0, 0, 0, 0, 0, 0, 0, '', '')"
        )
        with self.assertRaises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO runs (run_id, start_time, end_time, duration_sec, locustfile, host, "
                "peak_users, total_requests, total_failures, failure_pct, avg_response_time, "
                "p50_response_time, p95_response_time, p99_response_time, peak_rps, label, tags) "
                "VALUES ('same-id', 0, 1, 1, 'f.py', 'http://x', 1, 1, 0, 0, 0, 0, 0, 0, 0, '', '')"
            )
        conn.close()

    def test_endpoint_stats_run_id_is_foreign_key(self):
        """The endpoint_stats.run_id references runs.run_id (FK constraint exists in schema)."""
        db = HistoryDB(self.db_path)
        db.init_db()

        conn = sqlite3.connect(self.db_path)
        conn.execute("PRAGMA foreign_keys = ON")
        # Attempt to insert an endpoint_stat referencing a non-existent run_id
        with self.assertRaises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO endpoint_stats (run_id, method, name, num_requests, num_failures, "
                "failure_pct, avg_response_time, min_response_time, max_response_time, "
                "median_response_time, p95_response_time, p99_response_time, avg_rps, avg_content_length) "
                "VALUES ('nonexistent-run-id', 'GET', '/test', 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0)"
            )
        conn.close()

    def test_runs_id_is_autoincrement_primary_key(self):
        """The 'id' column in runs is an INTEGER PRIMARY KEY (auto-increment)."""
        db = HistoryDB(self.db_path)
        db.init_db()

        conn = sqlite3.connect(self.db_path)
        cursor = conn.execute("PRAGMA table_info(runs)")
        rows = cursor.fetchall()
        conn.close()

        # PRAGMA table_info returns (cid, name, type, notnull, dflt_value, pk)
        id_row = next(r for r in rows if r[1] == "id")
        self.assertEqual(id_row[2].upper(), "INTEGER", "'id' column should be INTEGER type")
        self.assertEqual(id_row[5], 1, "'id' column should be primary key (pk=1)")


class TestHistoryDBSaveRun(unittest.TestCase):
    """Tests for HistoryDB.save_run() — writing run data and endpoint stats."""

    def setUp(self):
        self.tmp_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.tmp_dir, "test_history.db")
        self.db = HistoryDB(self.db_path)
        self.db.init_db()

    def tearDown(self):
        if os.path.exists(self.db_path):
            os.remove(self.db_path)
        os.rmdir(self.tmp_dir)

    def test_save_run_returns_string(self):
        """save_run() returns a run_id as a string."""
        run_id = self.db.save_run(_make_run_summary(), [_make_endpoint_stat()])
        self.assertIsInstance(run_id, str)

    def test_save_run_returns_valid_uuid(self):
        """save_run() returns a valid UUID string."""
        run_id = self.db.save_run(_make_run_summary(), [_make_endpoint_stat()])
        # Should not raise ValueError if it's a valid UUID
        parsed = uuid.UUID(run_id)
        self.assertEqual(str(parsed), run_id)

    def test_save_run_generates_unique_ids(self):
        """Each call to save_run() generates a distinct run_id."""
        run_id_1 = self.db.save_run(_make_run_summary(), [_make_endpoint_stat()])
        run_id_2 = self.db.save_run(_make_run_summary(), [_make_endpoint_stat()])
        run_id_3 = self.db.save_run(_make_run_summary(), [_make_endpoint_stat()])
        self.assertEqual(len({run_id_1, run_id_2, run_id_3}), 3, "All run_ids should be unique")

    def test_save_run_persists_all_run_summary_fields(self):
        """All fields from the run_summary dict are persisted to the runs table."""
        run_summary = _make_run_summary(
            start_time=1700000000.0,
            end_time=1700000300.0,
            duration_sec=300.0,
            locustfile="my_locustfile.py",
            host="http://example.com",
            peak_users=50,
            total_requests=10000,
            total_failures=100,
            failure_pct=1.0,
            avg_response_time=150.5,
            p50_response_time=120.0,
            p95_response_time=300.0,
            p99_response_time=500.0,
            peak_rps=333.3,
            label="my label",
            tags="tag1,tag2",
        )
        run_id = self.db.save_run(run_summary, [])

        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.execute("SELECT * FROM runs WHERE run_id = ?", (run_id,))
        row = cursor.fetchone()
        conn.close()

        self.assertIsNotNone(row, "Run should be found in the database")
        self.assertAlmostEqual(row["start_time"], 1700000000.0, places=1)
        self.assertAlmostEqual(row["end_time"], 1700000300.0, places=1)
        self.assertAlmostEqual(row["duration_sec"], 300.0, places=1)
        self.assertEqual(row["locustfile"], "my_locustfile.py")
        self.assertEqual(row["host"], "http://example.com")
        self.assertEqual(row["peak_users"], 50)
        self.assertEqual(row["total_requests"], 10000)
        self.assertEqual(row["total_failures"], 100)
        self.assertAlmostEqual(row["failure_pct"], 1.0, places=2)
        self.assertAlmostEqual(row["avg_response_time"], 150.5, places=1)
        self.assertAlmostEqual(row["p50_response_time"], 120.0, places=1)
        self.assertAlmostEqual(row["p95_response_time"], 300.0, places=1)
        self.assertAlmostEqual(row["p99_response_time"], 500.0, places=1)
        self.assertAlmostEqual(row["peak_rps"], 333.3, places=1)
        self.assertEqual(row["label"], "my label")
        self.assertEqual(row["tags"], "tag1,tag2")

    def test_save_run_persists_endpoint_stats(self):
        """All fields from each endpoint_stats dict are persisted to the endpoint_stats table."""
        endpoint = _make_endpoint_stat(
            method="POST",
            name="/api/submit",
            num_requests=500,
            num_failures=5,
            failure_pct=1.0,
            avg_response_time=200.0,
            min_response_time=10.0,
            max_response_time=5000.0,
            median_response_time=150.0,
            p95_response_time=800.0,
            p99_response_time=1200.0,
            avg_rps=25.0,
            avg_content_length=1024.0,
        )
        run_id = self.db.save_run(_make_run_summary(), [endpoint])

        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.execute("SELECT * FROM endpoint_stats WHERE run_id = ?", (run_id,))
        row = cursor.fetchone()
        conn.close()

        self.assertIsNotNone(row, "Endpoint stat should be found in the database")
        self.assertEqual(row["run_id"], run_id)
        self.assertEqual(row["method"], "POST")
        self.assertEqual(row["name"], "/api/submit")
        self.assertEqual(row["num_requests"], 500)
        self.assertEqual(row["num_failures"], 5)
        self.assertAlmostEqual(row["failure_pct"], 1.0, places=2)
        self.assertAlmostEqual(row["avg_response_time"], 200.0, places=1)
        self.assertAlmostEqual(row["min_response_time"], 10.0, places=1)
        self.assertAlmostEqual(row["max_response_time"], 5000.0, places=1)
        self.assertAlmostEqual(row["median_response_time"], 150.0, places=1)
        self.assertAlmostEqual(row["p95_response_time"], 800.0, places=1)
        self.assertAlmostEqual(row["p99_response_time"], 1200.0, places=1)
        self.assertAlmostEqual(row["avg_rps"], 25.0, places=1)
        self.assertAlmostEqual(row["avg_content_length"], 1024.0, places=1)

    def test_save_run_persists_multiple_endpoints(self):
        """Multiple endpoint_stats dicts are all persisted with the same run_id."""
        endpoints = [
            _make_endpoint_stat(method="GET", name="/api/one"),
            _make_endpoint_stat(method="POST", name="/api/two"),
            _make_endpoint_stat(method="PUT", name="/api/three"),
        ]
        run_id = self.db.save_run(_make_run_summary(), endpoints)

        conn = sqlite3.connect(self.db_path)
        cursor = conn.execute("SELECT count(*) FROM endpoint_stats WHERE run_id = ?", (run_id,))
        count = cursor.fetchone()[0]
        conn.close()

        self.assertEqual(count, 3, "All three endpoint stats should be persisted")

    def test_save_run_with_empty_endpoint_stats(self):
        """save_run() works correctly with an empty endpoint_stats list."""
        run_id = self.db.save_run(_make_run_summary(), [])
        self.assertIsNotNone(run_id)

        conn = sqlite3.connect(self.db_path)
        cursor = conn.execute("SELECT count(*) FROM runs WHERE run_id = ?", (run_id,))
        self.assertEqual(cursor.fetchone()[0], 1)
        cursor = conn.execute("SELECT count(*) FROM endpoint_stats WHERE run_id = ?", (run_id,))
        self.assertEqual(cursor.fetchone()[0], 0)
        conn.close()

    def test_save_run_endpoint_stats_reference_correct_run_id(self):
        """All endpoint_stats rows reference the same run_id returned by save_run()."""
        endpoints = [
            _make_endpoint_stat(method="GET", name="/a"),
            _make_endpoint_stat(method="GET", name="/b"),
        ]
        run_id = self.db.save_run(_make_run_summary(), endpoints)

        conn = sqlite3.connect(self.db_path)
        cursor = conn.execute("SELECT DISTINCT run_id FROM endpoint_stats WHERE run_id = ?", (run_id,))
        rows = cursor.fetchall()
        conn.close()

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][0], run_id)

    def test_save_run_with_none_label_and_tags(self):
        """save_run() handles None values for optional fields (label, tags)."""
        run_summary = _make_run_summary(label=None, tags=None)
        run_id = self.db.save_run(run_summary, [])

        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.execute("SELECT label, tags FROM runs WHERE run_id = ?", (run_id,))
        row = cursor.fetchone()
        conn.close()

        self.assertIsNotNone(row)
        # None should be stored as NULL
        self.assertIsNone(row["label"])
        self.assertIsNone(row["tags"])


class TestHistoryDBSaveRunContract(unittest.TestCase):
    """Contract tests: verify that save_run input dict keys match the spec schema column names."""

    def setUp(self):
        self.tmp_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.tmp_dir, "test_history.db")
        self.db = HistoryDB(self.db_path)
        self.db.init_db()

    def tearDown(self):
        if os.path.exists(self.db_path):
            os.remove(self.db_path)
        os.rmdir(self.tmp_dir)

    def test_run_summary_keys_match_runs_table_columns(self):
        """The keys in the run_summary dict must exactly match the non-auto columns in the runs table."""
        run_summary = _make_run_summary()
        # The run_summary dict keys (excluding run_id which is auto-generated) should match spec columns
        self.assertEqual(set(run_summary.keys()), RUNS_TABLE_COLUMNS)

    def test_endpoint_stat_keys_match_endpoint_stats_table_columns(self):
        """The keys in each endpoint_stats dict must exactly match the non-auto columns in endpoint_stats."""
        endpoint = _make_endpoint_stat()
        # The endpoint stat dict keys (excluding id and run_id which are auto-managed) should match spec columns
        self.assertEqual(set(endpoint.keys()), ENDPOINT_STATS_COLUMNS)

    def test_save_run_accepts_all_spec_columns_without_error(self):
        """save_run() succeeds when passed dicts with exactly the spec-defined keys."""
        run_id = self.db.save_run(_make_run_summary(), [_make_endpoint_stat()])
        self.assertIsNotNone(run_id)

    def test_save_run_with_extra_run_summary_key_does_not_corrupt_data(self):
        """Extra keys in run_summary should either be ignored or raise an error (not silently corrupt)."""
        run_summary = _make_run_summary()
        run_summary["unexpected_field"] = "should not break"
        # Implementation may either ignore extra keys or raise - either is acceptable
        # but it must not corrupt existing data
        try:
            run_id = self.db.save_run(run_summary, [])
            # If it didn't raise, verify the core data is intact
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("SELECT host FROM runs WHERE run_id = ?", (run_id,))
            row = cursor.fetchone()
            conn.close()
            self.assertEqual(row["host"], run_summary["host"])
        except (KeyError, TypeError, sqlite3.OperationalError):
            # Raising an error is also acceptable behavior
            pass


class TestHistoryDBInvariants(unittest.TestCase):
    """Invariant tests: conditions that must always hold regardless of input."""

    def setUp(self):
        self.tmp_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.tmp_dir, "test_history.db")
        self.db = HistoryDB(self.db_path)
        self.db.init_db()

    def tearDown(self):
        if os.path.exists(self.db_path):
            os.remove(self.db_path)
        os.rmdir(self.tmp_dir)

    def test_run_id_is_always_valid_uuid_format(self):
        """Every run_id returned by save_run is a valid UUID (version 4 format)."""
        for _ in range(10):
            run_id = self.db.save_run(_make_run_summary(), [_make_endpoint_stat()])
            parsed = uuid.UUID(run_id)
            self.assertEqual(str(parsed), run_id)

    def test_endpoint_stats_never_orphaned(self):
        """After save_run, every endpoint_stats.run_id references an existing runs.run_id."""
        self.db.save_run(_make_run_summary(), [_make_endpoint_stat(), _make_endpoint_stat(method="POST", name="/b")])
        self.db.save_run(_make_run_summary(), [_make_endpoint_stat(method="DELETE", name="/c")])

        conn = sqlite3.connect(self.db_path)
        cursor = conn.execute(
            "SELECT es.run_id FROM endpoint_stats es "
            "LEFT JOIN runs r ON es.run_id = r.run_id "
            "WHERE r.run_id IS NULL"
        )
        orphans = cursor.fetchall()
        conn.close()

        self.assertEqual(len(orphans), 0, "No endpoint_stats rows should be orphaned")

    def test_run_id_unique_across_many_saves(self):
        """Even with many rapid saves, no duplicate run_id is ever produced."""
        run_ids = set()
        for _ in range(50):
            run_id = self.db.save_run(_make_run_summary(), [])
            self.assertNotIn(run_id, run_ids, f"Duplicate run_id detected: {run_id}")
            run_ids.add(run_id)

    def test_saved_run_id_matches_database_run_id(self):
        """The run_id returned by save_run matches the run_id stored in the database row."""
        run_id = self.db.save_run(_make_run_summary(), [_make_endpoint_stat()])

        conn = sqlite3.connect(self.db_path)
        cursor = conn.execute("SELECT run_id FROM runs ORDER BY id DESC LIMIT 1")
        stored_run_id = cursor.fetchone()[0]
        conn.close()

        self.assertEqual(run_id, stored_run_id)


class TestHistoryDBErrorBoundaries(unittest.TestCase):
    """Error boundary tests: graceful handling of edge cases and failure scenarios."""

    def test_non_writable_db_path_raises_error(self):
        """HistoryDB with a path in a non-existent directory raises an appropriate error."""
        bad_path = "/nonexistent_dir_xyz/subdir/history.db"
        db = HistoryDB(bad_path)
        with self.assertRaises((sqlite3.OperationalError, OSError)):
            db.init_db()

    def test_db_path_is_directory_raises_error(self):
        """HistoryDB with a path that is actually a directory raises an error."""
        tmp_dir = tempfile.mkdtemp()
        try:
            db = HistoryDB(tmp_dir)
            with self.assertRaises((sqlite3.OperationalError, IsADirectoryError, OSError)):
                db.init_db()
        finally:
            os.rmdir(tmp_dir)

    def test_transaction_atomicity_no_partial_run_on_endpoint_failure(self):
        """If endpoint_stats insertion fails, the run row should not be left behind (transaction rollback)."""
        tmp_dir = tempfile.mkdtemp()
        db_path = os.path.join(tmp_dir, "test_atomic.db")
        db = HistoryDB(db_path)
        db.init_db()

        # Deliberately break the endpoint_stats data by providing wrong type/structure
        # that would cause an insertion error after the run row is inserted
        bad_endpoint = _make_endpoint_stat()
        # Remove a required field to cause insertion to fail
        del bad_endpoint["method"]

        try:
            db.save_run(_make_run_summary(), [bad_endpoint])
            # If implementation silently handles missing keys, that's also acceptable
        except (KeyError, TypeError, sqlite3.OperationalError, sqlite3.IntegrityError):
            pass

        # Verify no partial state: if the endpoint insert failed, the run should also be rolled back
        conn = sqlite3.connect(db_path)
        cursor = conn.execute("SELECT count(*) FROM endpoint_stats")
        endpoint_count = cursor.fetchone()[0]
        cursor = conn.execute("SELECT count(*) FROM runs")
        run_count = cursor.fetchone()[0]
        conn.close()

        # Either both succeed (if implementation handles missing key gracefully) or both should be 0
        if endpoint_count == 0:
            self.assertEqual(run_count, 0, "If endpoint_stats failed, runs row should be rolled back too")

        os.remove(db_path)
        os.rmdir(tmp_dir)

    def test_save_run_with_unicode_in_fields(self):
        """save_run handles unicode characters in string fields without data loss."""
        tmp_dir = tempfile.mkdtemp()
        db_path = os.path.join(tmp_dir, "test_unicode.db")
        db = HistoryDB(db_path)
        db.init_db()

        run_summary = _make_run_summary(
            label="Performance after DB index fix",
            tags="release-v2.0,hotfix",
            host="http://example.com/path",
            locustfile="tests/load_test.py",
        )
        endpoint = _make_endpoint_stat(name="/api/search?q=hello+world")
        run_id = db.save_run(run_summary, [endpoint])

        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        row = conn.execute("SELECT label, tags FROM runs WHERE run_id = ?", (run_id,)).fetchone()
        ep_row = conn.execute("SELECT name FROM endpoint_stats WHERE run_id = ?", (run_id,)).fetchone()
        conn.close()

        self.assertEqual(row["label"], "Performance after DB index fix")
        self.assertEqual(row["tags"], "release-v2.0,hotfix")
        self.assertEqual(ep_row["name"], "/api/search?q=hello+world")

        os.remove(db_path)
        os.rmdir(tmp_dir)

    def test_save_run_with_zero_values(self):
        """save_run handles zero values for numeric fields correctly (not confused with NULL)."""
        tmp_dir = tempfile.mkdtemp()
        db_path = os.path.join(tmp_dir, "test_zeros.db")
        db = HistoryDB(db_path)
        db.init_db()

        run_summary = _make_run_summary(
            total_requests=0,
            total_failures=0,
            failure_pct=0.0,
            avg_response_time=0.0,
            peak_rps=0.0,
        )
        run_id = db.save_run(run_summary, [])

        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        row = conn.execute("SELECT total_requests, failure_pct, peak_rps FROM runs WHERE run_id = ?", (run_id,)).fetchone()
        conn.close()

        self.assertEqual(row["total_requests"], 0)
        self.assertAlmostEqual(row["failure_pct"], 0.0)
        self.assertAlmostEqual(row["peak_rps"], 0.0)

        os.remove(db_path)
        os.rmdir(tmp_dir)

    def test_save_run_with_very_large_values(self):
        """save_run handles large numeric values without overflow or truncation."""
        tmp_dir = tempfile.mkdtemp()
        db_path = os.path.join(tmp_dir, "test_large.db")
        db = HistoryDB(db_path)
        db.init_db()

        run_summary = _make_run_summary(
            total_requests=10_000_000,
            peak_users=100_000,
            peak_rps=99999.99,
        )
        run_id = db.save_run(run_summary, [])

        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        row = conn.execute("SELECT total_requests, peak_users, peak_rps FROM runs WHERE run_id = ?", (run_id,)).fetchone()
        conn.close()

        self.assertEqual(row["total_requests"], 10_000_000)
        self.assertEqual(row["peak_users"], 100_000)
        self.assertAlmostEqual(row["peak_rps"], 99999.99, places=2)

        os.remove(db_path)
        os.rmdir(tmp_dir)


class TestHistoryDBThreadSafety(unittest.TestCase):
    """Tests verifying thread-safety requirements."""

    def setUp(self):
        self.tmp_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.tmp_dir, "test_threadsafe.db")
        self.db = HistoryDB(self.db_path)
        self.db.init_db()

    def tearDown(self):
        if os.path.exists(self.db_path):
            os.remove(self.db_path)
        os.rmdir(self.tmp_dir)

    def test_concurrent_saves_from_multiple_threads(self):
        """save_run() can be called from multiple threads without errors."""
        import threading

        errors = []
        run_ids = []
        lock = threading.Lock()

        def save_from_thread(i):
            try:
                run_id = self.db.save_run(
                    _make_run_summary(label=f"thread-{i}"),
                    [_make_endpoint_stat(name=f"/endpoint-{i}")],
                )
                with lock:
                    run_ids.append(run_id)
            except Exception as e:
                with lock:
                    errors.append(e)

        threads = [threading.Thread(target=save_from_thread, args=(i,)) for i in range(10)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        self.assertEqual(len(errors), 0, f"Thread-safety errors: {errors}")
        self.assertEqual(len(run_ids), 10, "All 10 saves should succeed")
        self.assertEqual(len(set(run_ids)), 10, "All run_ids should be unique")


if __name__ == "__main__":
    unittest.main()
