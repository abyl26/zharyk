"""Хранилище: адреса подписчиков, текущий график и отметки об отправленных уведомлениях (SQLite)."""
from __future__ import annotations

import sqlite3
from datetime import date

from .azhk import Outage

MAX_ADDRESSES = 5

SCHEMA = """
CREATE TABLE IF NOT EXISTS addresses (
    chat_id INTEGER NOT NULL,
    query   TEXT    NOT NULL,
    UNIQUE (chat_id, query)
);
CREATE TABLE IF NOT EXISTS outages (
    key    TEXT PRIMARY KEY,
    day    TEXT NOT NULL,
    time   TEXT NOT NULL,
    unit   TEXT NOT NULL,
    object TEXT NOT NULL,
    place  TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sent (
    chat_id    INTEGER NOT NULL,
    outage_key TEXT    NOT NULL,
    kind       TEXT    NOT NULL,   -- 'eve' (накануне) или 'morning' (в день отключения)
    UNIQUE (chat_id, outage_key, kind)
);
CREATE TABLE IF NOT EXISTS meta (k TEXT PRIMARY KEY, v TEXT);
"""


class DB:
    def __init__(self, path: str) -> None:
        self.conn = sqlite3.connect(path)
        self.conn.executescript(SCHEMA)

    # --- адреса ---
    def add_address(self, chat_id: int, query: str) -> bool:
        if len(self.addresses(chat_id)) >= MAX_ADDRESSES:
            return False
        with self.conn:
            self.conn.execute("INSERT OR IGNORE INTO addresses VALUES (?, ?)", (chat_id, query))
        return True

    def addresses(self, chat_id: int) -> list[str]:
        rows = self.conn.execute("SELECT query FROM addresses WHERE chat_id=? ORDER BY rowid", (chat_id,))
        return [r[0] for r in rows]

    def clear_addresses(self, chat_id: int) -> None:
        with self.conn:
            self.conn.execute("DELETE FROM addresses WHERE chat_id=?", (chat_id,))

    def all_addresses(self) -> list[tuple[int, str]]:
        return list(self.conn.execute("SELECT chat_id, query FROM addresses"))

    # --- график ---
    def replace_outages(self, outages: list[Outage]) -> None:
        with self.conn:
            self.conn.execute("DELETE FROM outages")
            self.conn.executemany(
                "INSERT OR IGNORE INTO outages VALUES (?, ?, ?, ?, ?, ?)",
                [(o.key, o.day.isoformat(), o.time, o.unit, o.object, o.place) for o in outages],
            )

    def outages(self, since: date) -> list[Outage]:
        rows = self.conn.execute(
            "SELECT day, time, unit, object, place FROM outages WHERE day>=? ORDER BY day, time",
            (since.isoformat(),),
        )
        return [Outage(date.fromisoformat(d), t, u, o, p) for d, t, u, o, p in rows]

    # --- уведомления ---
    def mark_sent(self, chat_id: int, key: str, kind: str) -> bool:
        """True, если отметка новая (уведомление ещё не отправляли)."""
        with self.conn:
            cur = self.conn.execute("INSERT OR IGNORE INTO sent VALUES (?, ?, ?)", (chat_id, key, kind))
        return cur.rowcount == 1

    def get(self, k: str) -> str | None:
        row = self.conn.execute("SELECT v FROM meta WHERE k=?", (k,)).fetchone()
        return row[0] if row else None

    def set(self, k: str, v: str) -> None:
        with self.conn:
            self.conn.execute("INSERT OR REPLACE INTO meta VALUES (?, ?)", (k, v))
