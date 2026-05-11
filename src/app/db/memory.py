import sqlite3
from pathlib import Path
from typing import Any, List, Tuple

class MemoryDB:
    """Simple SQLite wrapper for transient agent memory.

    Stores a table ``events`` with ``id``, ``timestamp`` and ``payload`` JSON.
    The DB lives in the ``logs`` directory so it is persisted across runs but
    easy to delete for a fresh start.
    """

    def __init__(self, db_name: str = "memory.db") -> None:
        project_root = Path(__file__).resolve().parents[3]
        self.db_path = project_root / "logs" / db_name
        self._ensure_db()

    def _ensure_db(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ts TEXT NOT NULL,
                    payload TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def add_event(self, timestamp: str, payload: str) -> None:
        """Insert a new memory event.

        ``payload`` should be a JSON‑serialisable string; we keep it as TEXT
        to stay lightweight.
        """
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT INTO events (ts, payload) VALUES (?, ?)", (timestamp, payload)
            )
            conn.commit()

    def fetch_all(self) -> List[Tuple[int, str, str]]:
        """Return all stored events ordered by insertion time."""
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.execute("SELECT id, ts, payload FROM events ORDER BY id ASC")
            return list(cur.fetchall())

    def clear(self) -> None:
        """Remove all rows – useful for testing or fresh runs."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("DELETE FROM events")
            conn.commit()

    def close(self) -> None:
        # No persistent connection kept open; method kept for API symmetry.
        pass
