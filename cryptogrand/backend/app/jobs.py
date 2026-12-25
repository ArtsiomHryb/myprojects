import asyncio
import logging
import shutil
import sqlite3
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


class JobManager:
    def __init__(self, db_path: Path, jobs_dir: Path, ttl_days: int = 30):
        self.db_path = db_path
        self.jobs_dir = jobs_dir
        self.ttl_days = ttl_days
        self._cache: dict[str, dict[str, Any]] = {}
        self._ws_subs: dict[str, list] = {}
        self._create_counter = 0
        self._init_db()
        self._cleanup_old()

    def _conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=30.0)
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA busy_timeout=30000")
        return conn

    def _init_db(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._conn()) as conn, conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS jobs (
                    job_id TEXT PRIMARY KEY,
                    address TEXT NOT NULL,
                    chain TEXT NOT NULL,
                    depth TEXT NOT NULL,
                    status TEXT NOT NULL,
                    stage TEXT,
                    progress REAL DEFAULT 0.0,
                    error TEXT,
                    report_dir TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)

    def _cleanup_old(self) -> None:
        cutoff = (datetime.now(timezone.utc) - timedelta(days=self.ttl_days)).isoformat()
        crash_cutoff = (datetime.now(timezone.utc) - timedelta(minutes=30)).isoformat()
        with closing(self._conn()) as conn, conn:
            conn.execute(
                "UPDATE jobs SET status='failed', error='Server crashed during analysis' "
                "WHERE status IN ('processing', 'queued') AND updated_at < ?",
                (crash_cutoff,),
            )
            old = conn.execute(
                "SELECT job_id FROM jobs WHERE created_at < ?", (cutoff,)
            ).fetchall()
            conn.execute("DELETE FROM jobs WHERE created_at < ?", (cutoff,))
        for (job_id,) in old:
            self._cache.pop(job_id, None)
            shutil.rmtree(self.jobs_dir / job_id, ignore_errors=True)

    def create(self, job_id: str, address: str, chain: str, depth: str) -> dict[str, Any]:
        self._create_counter += 1
        if self._create_counter % 20 == 0:
            self._cleanup_old()
        now = datetime.now(timezone.utc).isoformat()
        report_dir = self.jobs_dir / job_id
        try:
            report_dir.mkdir(parents=True, exist_ok=True)
        except OSError as e:
            raise RuntimeError(f"Cannot create job dir {report_dir}: {e}") from e
        status = {
            "job_id": job_id, "status": "queued", "stage": "queued",
            "progress": 0.0, "error": None, "report_dir": str(report_dir),
        }
        with closing(self._conn()) as conn, conn:
            conn.execute(
                "INSERT INTO jobs VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (job_id, address, chain, depth, "queued", "queued",
                 0.0, None, str(report_dir), now, now),
            )
        self._cache[job_id] = status
        return status

    def get(self, job_id: str) -> dict[str, Any] | None:
        if job_id in self._cache:
            return self._cache[job_id]
        with closing(self._conn()) as conn:
            row = conn.execute(
                "SELECT job_id, status, stage, progress, error, report_dir "
                "FROM jobs WHERE job_id = ?", (job_id,),
            ).fetchone()
        if not row:
            return None
        status = dict(zip(
            ("job_id", "status", "stage", "progress", "error", "report_dir"), row
        ))
        self._cache[job_id] = status
        return status

    async def update_progress(self, job_id: str, stage: str, progress: float) -> None:
        now = datetime.now(timezone.utc).isoformat()
        if job_id in self._cache:
            self._cache[job_id].update({"stage": stage, "progress": progress})
        with closing(self._conn()) as conn, conn:
            conn.execute(
                "UPDATE jobs SET stage=?, progress=?, updated_at=? WHERE job_id=?",
                (stage, progress, now, job_id),
            )
        await self._broadcast(job_id, {
            "job_id": job_id, "stage": stage, "progress": progress, "status": "processing",
        })

    async def finalize(self, job_id: str, error: str | None = None) -> None:
        now = datetime.now(timezone.utc).isoformat()
        update = ({"status": "done", "stage": "done", "progress": 1.0, "error": None}
                  if error is None else {"status": "failed", "error": error})
        if job_id in self._cache:
            self._cache[job_id].update(update)
        with closing(self._conn()) as conn, conn:
            conn.execute(
                "UPDATE jobs SET status=?, error=?, updated_at=? WHERE job_id=?",
                (update["status"], error, now, job_id),
            )
        await self._broadcast(job_id, {**update, "job_id": job_id})
        for ws in self._ws_subs.pop(job_id, []):
            try:
                await ws.close()
            except Exception:
                pass

    def find_active(self, address: str, chain: str) -> dict | None:
        cutoff = (datetime.now(timezone.utc) - timedelta(minutes=30)).isoformat()
        with closing(self._conn()) as conn:
            row = conn.execute(
                "SELECT job_id FROM jobs WHERE address=? AND chain=? "
                "AND status IN ('queued','processing') AND updated_at >= ? "
                "ORDER BY created_at DESC LIMIT 1",
                (address, chain, cutoff),
            ).fetchone()
        return self.get(row[0]) if row else None

    def active_count(self) -> int:
        with closing(self._conn()) as conn:
            row = conn.execute(
                "SELECT COUNT(*) FROM jobs WHERE status IN ('queued','processing')"
            ).fetchone()
        return row[0] if row else 0

    def subscribe(self, job_id: str, ws) -> None:
        self._ws_subs.setdefault(job_id, []).append(ws)

    def unsubscribe(self, job_id: str, ws) -> None:
        if job_id in self._ws_subs:
            try:
                self._ws_subs[job_id].remove(ws)
            except ValueError:
                pass

    async def _broadcast(self, job_id: str, payload: dict) -> None:
        for ws in list(self._ws_subs.get(job_id, [])):
            try:
                await asyncio.wait_for(ws.send_json(payload), timeout=2.0)
            except (Exception, asyncio.TimeoutError):
                self.unsubscribe(job_id, ws)

    def report_dir(self, job_id: str) -> Path:
        return self.jobs_dir / job_id
