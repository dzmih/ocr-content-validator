import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from config import DB_PATH


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _connect() -> sqlite3.Connection:
    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with _connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS jobs (
                job_id TEXT PRIMARY KEY,
                status TEXT NOT NULL,
                result_json TEXT,
                error TEXT,
                processing_ms REAL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )

        columns = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(jobs)").fetchall()
        }
        if "processing_ms" not in columns:
            conn.execute("ALTER TABLE jobs ADD COLUMN processing_ms REAL")


def create_job(job_id: str) -> None:
    now = _now_iso()
    with _connect() as conn:
        conn.execute(
            """
            INSERT INTO jobs (job_id, status, result_json, error, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (job_id, "processing", None, None, now, now),
        )


def complete_job(job_id: str, result: dict) -> None:
    with _connect() as conn:
        conn.execute(
            """
            UPDATE jobs
            SET status = ?, result_json = ?, error = NULL, updated_at = ?
            WHERE job_id = ?
            """,
            ("completed", json.dumps(result), _now_iso(), job_id),
        )


def fail_job(job_id: str, error: str) -> None:
    with _connect() as conn:
        conn.execute(
            """
            UPDATE jobs
            SET status = ?, error = ?, updated_at = ?
            WHERE job_id = ?
            """,
            ("failed", error, _now_iso(), job_id),
        )


def set_job_timing(job_id: str, processing_ms: float) -> None:
    with _connect() as conn:
        conn.execute(
            """
            UPDATE jobs
            SET processing_ms = ?, updated_at = ?
            WHERE job_id = ?
            """,
            (processing_ms, _now_iso(), job_id),
        )


def get_job(job_id: str) -> dict | None:
    with _connect() as conn:
        row = conn.execute(
            "SELECT job_id, status, result_json, error FROM jobs WHERE job_id = ?",
            (job_id,),
        ).fetchone()

    if row is None:
        return None

    payload = {"status": row["status"]}
    if row["status"] == "completed":
        payload["result"] = json.loads(row["result_json"] or "{}")
    elif row["status"] == "failed":
        payload["error"] = row["error"]

    return payload


def get_metrics() -> dict:
    with _connect() as conn:
        row = conn.execute(
            """
            SELECT
                COUNT(*) AS total_jobs,
                SUM(CASE WHEN status = 'processing' THEN 1 ELSE 0 END) AS processing_jobs,
                SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) AS completed_jobs,
                SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) AS failed_jobs,
                AVG(processing_ms) AS avg_processing_ms
            FROM jobs
            """
        ).fetchone()

    total_jobs = int(row["total_jobs"] or 0)
    failed_jobs = int(row["failed_jobs"] or 0)
    completed_jobs = int(row["completed_jobs"] or 0)
    processing_jobs = int(row["processing_jobs"] or 0)
    avg_processing_ms = float(row["avg_processing_ms"] or 0.0)
    failed_ratio = (failed_jobs / total_jobs) if total_jobs else 0.0

    return {
        "total_jobs": total_jobs,
        "processing_jobs": processing_jobs,
        "completed_jobs": completed_jobs,
        "failed_jobs": failed_jobs,
        "failed_ratio": failed_ratio,
        "avg_processing_ms": round(avg_processing_ms, 2),
    }