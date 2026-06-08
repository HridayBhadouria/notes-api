"""A tiny SQLite-backed store for notes.

Kept deliberately small and dependency-free (standard-library ``sqlite3``)
so the API layer stays easy to read and test. Tags are stored as a JSON
array in a text column.
"""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class Store:
    def __init__(self, path: str = ":memory:") -> None:
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self) -> None:
        self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS notes (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                title      TEXT NOT NULL,
                body       TEXT NOT NULL DEFAULT '',
                tags       TEXT NOT NULL DEFAULT '[]',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        self.conn.commit()

    @staticmethod
    def _to_note(row: sqlite3.Row) -> dict:
        return {
            "id": row["id"],
            "title": row["title"],
            "body": row["body"],
            "tags": json.loads(row["tags"]),
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }

    def create(self, data: dict) -> dict:
        now = _now_iso()
        cur = self.conn.execute(
            "INSERT INTO notes (title, body, tags, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
            (data["title"], data.get("body", ""), json.dumps(data.get("tags", [])), now, now),
        )
        self.conn.commit()
        return self.get(cur.lastrowid)

    def get(self, note_id: int) -> dict | None:
        row = self.conn.execute("SELECT * FROM notes WHERE id = ?", (note_id,)).fetchone()
        return self._to_note(row) if row else None

    def list(self, tag: str | None = None, q: str | None = None,
             limit: int = 50, offset: int = 0) -> list[dict]:
        sql = "SELECT * FROM notes"
        clauses, params = [], []
        if q:
            clauses.append("(title LIKE ? OR body LIKE ?)")
            params += [f"%{q}%", f"%{q}%"]
        if tag:
            # tags is a JSON array; match the quoted tag token
            clauses.append("tags LIKE ?")
            params.append(f'%"{tag}"%')
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        sql += " ORDER BY id DESC LIMIT ? OFFSET ?"
        params += [limit, offset]
        rows = self.conn.execute(sql, params).fetchall()
        return [self._to_note(r) for r in rows]

    def update(self, note_id: int, data: dict) -> dict | None:
        current = self.get(note_id)
        if current is None:
            return None
        merged = {**current, **{k: v for k, v in data.items() if v is not None}}
        self.conn.execute(
            "UPDATE notes SET title = ?, body = ?, tags = ?, updated_at = ? WHERE id = ?",
            (merged["title"], merged["body"], json.dumps(merged["tags"]), _now_iso(), note_id),
        )
        self.conn.commit()
        return self.get(note_id)

    def delete(self, note_id: int) -> bool:
        cur = self.conn.execute("DELETE FROM notes WHERE id = ?", (note_id,))
        self.conn.commit()
        return cur.rowcount > 0
