"""SQLite storage layer for ActivityPulse."""

import sqlite3
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple


class ActivityStorage:
    """Handles local SQLite persistence for time-sampled activity records."""

    def __init__(self, db_path: str = "activity_pulse.db") -> None:
        self.db_path = db_path
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS activity_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    app_name TEXT NOT NULL,
                    window_title TEXT NOT NULL,
                    category TEXT NOT NULL,
                    duration_seconds INTEGER NOT NULL,
                    is_idle INTEGER NOT NULL DEFAULT 0
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_activity_timestamp ON activity_logs(timestamp)"
            )
            conn.commit()

    def record(
        self,
        app_name: str,
        window_title: str,
        category: str,
        duration_seconds: int,
        is_idle: bool = False,
        timestamp: Optional[datetime] = None,
    ) -> int:
        ts = (timestamp or datetime.now()).isoformat(timespec="seconds")
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO activity_logs (timestamp, app_name, window_title, category, duration_seconds, is_idle)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (ts, app_name, window_title, category, int(duration_seconds), int(is_idle)),
            )
            conn.commit()
            return int(cur.lastrowid)

    def fetch_since(self, since: datetime) -> List[Dict]:
        since_str = since.isoformat(timespec="seconds")
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, timestamp, app_name, window_title, category, duration_seconds, is_idle
                FROM activity_logs
                WHERE timestamp >= ?
                ORDER BY timestamp ASC
                """,
                (since_str,),
            ).fetchall()
        return [dict(r) for r in rows]

    def fetch_between(self, start: datetime, end: datetime) -> List[Dict]:
        start_str = start.isoformat(timespec="seconds")
        end_str = end.isoformat(timespec="seconds")
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, timestamp, app_name, window_title, category, duration_seconds, is_idle
                FROM activity_logs
                WHERE timestamp >= ? AND timestamp <= ?
                ORDER BY timestamp ASC
                """,
                (start_str, end_str),
            ).fetchall()
        return [dict(r) for r in rows]

    def fetch_today(self) -> List[Dict]:
        now = datetime.now()
        start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        return self.fetch_since(start)

    def fetch_last_minutes(self, minutes: int) -> List[Dict]:
        return self.fetch_since(datetime.now() - timedelta(minutes=minutes))

    def get_totals(self, rows: List[Dict]) -> Tuple[int, int]:
        active = sum(r["duration_seconds"] for r in rows if not r["is_idle"])
        idle = sum(r["duration_seconds"] for r in rows if r["is_idle"])
        return active, idle
