"""SQLite storage: owned sets, their part lists, and a Rebrickable response cache."""

from __future__ import annotations

import json
import sqlite3
import time
from typing import Any, Iterable

from .config import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS sets (
    set_num     TEXT PRIMARY KEY,
    name        TEXT NOT NULL,
    year        INTEGER,
    num_parts   INTEGER,
    img_url     TEXT,
    theme_id    INTEGER,
    copies      INTEGER NOT NULL DEFAULT 1,
    added_at    REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS set_parts (
    set_num     TEXT NOT NULL,
    part_num    TEXT NOT NULL,
    name        TEXT NOT NULL,
    color_id    INTEGER NOT NULL,
    color_name  TEXT NOT NULL,
    color_rgb   TEXT,
    quantity    INTEGER NOT NULL,
    img_url     TEXT,
    PRIMARY KEY (set_num, part_num, color_id),
    FOREIGN KEY (set_num) REFERENCES sets(set_num) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS http_cache (
    url         TEXT PRIMARY KEY,
    body        TEXT NOT NULL,
    fetched_at  REAL NOT NULL
);
"""


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init() -> None:
    with connect() as conn:
        conn.executescript(SCHEMA)


# --- owned sets -------------------------------------------------------------


def add_set(set_info: dict[str, Any], parts: Iterable[dict[str, Any]]) -> None:
    """Insert or replace a set and its part list."""
    with connect() as conn:
        existing = conn.execute(
            "SELECT copies FROM sets WHERE set_num = ?", (set_info["set_num"],)
        ).fetchone()
        copies = existing["copies"] if existing else 1
        conn.execute(
            """INSERT INTO sets (set_num, name, year, num_parts, img_url, theme_id, copies, added_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(set_num) DO UPDATE SET
                   name=excluded.name, year=excluded.year, num_parts=excluded.num_parts,
                   img_url=excluded.img_url, theme_id=excluded.theme_id""",
            (
                set_info["set_num"],
                set_info.get("name", set_info["set_num"]),
                set_info.get("year"),
                set_info.get("num_parts"),
                set_info.get("set_img_url"),
                set_info.get("theme_id"),
                copies,
                time.time(),
            ),
        )
        conn.execute("DELETE FROM set_parts WHERE set_num = ?", (set_info["set_num"],))
        conn.executemany(
            """INSERT INTO set_parts
               (set_num, part_num, name, color_id, color_name, color_rgb, quantity, img_url)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(set_num, part_num, color_id)
               DO UPDATE SET quantity = quantity + excluded.quantity""",
            [
                (
                    set_info["set_num"],
                    p["part_num"],
                    p["name"],
                    p["color_id"],
                    p["color_name"],
                    p.get("color_rgb"),
                    p["quantity"],
                    p.get("img_url"),
                )
                for p in parts
            ],
        )


def set_copies(set_num: str, copies: int) -> None:
    with connect() as conn:
        conn.execute("UPDATE sets SET copies = ? WHERE set_num = ?", (max(1, copies), set_num))


def remove_set(set_num: str) -> None:
    with connect() as conn:
        conn.execute("DELETE FROM set_parts WHERE set_num = ?", (set_num,))
        conn.execute("DELETE FROM sets WHERE set_num = ?", (set_num,))


def list_sets() -> list[dict[str, Any]]:
    with connect() as conn:
        rows = conn.execute("SELECT * FROM sets ORDER BY added_at DESC").fetchall()
    return [dict(r) for r in rows]


def has_set(set_num: str) -> bool:
    with connect() as conn:
        return (
            conn.execute("SELECT 1 FROM sets WHERE set_num = ?", (set_num,)).fetchone()
            is not None
        )


def inventory(set_nums: list[str] | None = None) -> list[dict[str, Any]]:
    """Combined part inventory across owned sets, multiplied by the number of copies.

    Passing ``set_nums`` narrows the inventory to those sets only.
    """
    query = """
        SELECT sp.part_num, sp.name, sp.color_id, sp.color_name, sp.color_rgb,
               SUM(sp.quantity * s.copies) AS quantity,
               MAX(sp.img_url) AS img_url,
               GROUP_CONCAT(DISTINCT sp.set_num) AS from_sets
        FROM set_parts sp
        JOIN sets s ON s.set_num = sp.set_num
    """
    params: list[Any] = []
    if set_nums:
        placeholders = ",".join("?" for _ in set_nums)
        query += f" WHERE sp.set_num IN ({placeholders})"
        params.extend(set_nums)
    query += " GROUP BY sp.part_num, sp.color_id ORDER BY quantity DESC"

    with connect() as conn:
        rows = conn.execute(query, params).fetchall()
    return [dict(r) for r in rows]


# --- http cache -------------------------------------------------------------


def cache_get(url: str, max_age: float = 30 * 24 * 3600) -> Any | None:
    with connect() as conn:
        row = conn.execute("SELECT body, fetched_at FROM http_cache WHERE url = ?", (url,)).fetchone()
    if row is None or time.time() - row["fetched_at"] > max_age:
        return None
    return json.loads(row["body"])


def cache_put(url: str, payload: Any) -> None:
    with connect() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO http_cache (url, body, fetched_at) VALUES (?, ?, ?)",
            (url, json.dumps(payload), time.time()),
        )
