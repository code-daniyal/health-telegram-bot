import json
import os
import sqlite3
from datetime import datetime, timezone

DB_PATH = os.getenv("HEALTHY_BOT_DB", "healthy_bot.db")
JSON_FALLBACK_FILE = "data.json"


def _connect() -> sqlite3.Connection:
    directory = os.path.dirname(os.path.abspath(DB_PATH))
    if directory:
        os.makedirs(directory, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db() -> None:
    with _connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id TEXT PRIMARY KEY,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS progress (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                weight REAL NOT NULL,
                height REAL NOT NULL,
                bmi REAL NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
            )
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_progress_user_id
            ON progress (user_id, id)
            """
        )
        conn.commit()


def _ensure_user(conn: sqlite3.Connection, user_id: str) -> None:
    now = datetime.now(timezone.utc).isoformat()
    conn.execute(
        """
        INSERT OR IGNORE INTO users (user_id, created_at)
        VALUES (?, ?)
        """,
        (user_id, now),
    )


def migrate_json_if_needed(json_path: str = JSON_FALLBACK_FILE) -> int:
    """Одноразовый перенос записей из data.json, если таблица progress ещё пуста."""
    init_db()
    if not os.path.exists(json_path):
        return 0

    try:
        with open(json_path, "r", encoding="utf-8") as file:
            raw = json.load(file)
    except (json.JSONDecodeError, OSError, TypeError, ValueError):
        return 0

    if not isinstance(raw, dict):
        return 0

    migrated = 0
    now = datetime.now(timezone.utc).isoformat()
    with _connect() as conn:
        existing_count = conn.execute("SELECT COUNT(*) AS cnt FROM progress").fetchone()["cnt"]
        if existing_count > 0:
            return 0

        for user_id, records in raw.items():
            if not isinstance(records, list):
                continue
            uid = str(user_id)
            has_valid = False
            for rec in records:
                if not isinstance(rec, dict):
                    continue
                if not all(k in rec for k in ("weight", "height", "bmi")):
                    continue
                try:
                    weight = float(rec["weight"])
                    height = float(rec["height"])
                    bmi = float(rec["bmi"])
                except (TypeError, ValueError):
                    continue
                if not has_valid:
                    _ensure_user(conn, uid)
                    has_valid = True
                created_at = str(rec.get("created_at") or now)
                conn.execute(
                    """
                    INSERT INTO progress (user_id, weight, height, bmi, created_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (uid, weight, height, bmi, created_at),
                )
                migrated += 1
        conn.commit()
    return migrated


def add_record(user_id, weight, height, bmi) -> bool:
    uid = str(user_id)
    now = datetime.now(timezone.utc).isoformat()
    try:
        init_db()
        w = float(weight)
        h = float(height)
        b = float(bmi)
        with _connect() as conn:
            _ensure_user(conn, uid)
            conn.execute(
                """
                INSERT INTO progress (user_id, weight, height, bmi, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (uid, w, h, b, now),
            )
            conn.commit()
        return True
    except (sqlite3.Error, TypeError, ValueError) as error:
        print(f"Ошибка сохранения в SQLite: {error}")
        return False


def get_user_progress(user_id) -> list:
    uid = str(user_id)
    try:
        init_db()
        with _connect() as conn:
            rows = conn.execute(
                """
                SELECT weight, height, bmi, created_at
                FROM progress
                WHERE user_id = ?
                ORDER BY id ASC
                """,
                (uid,),
            ).fetchall()
        return [
            {
                "weight": row["weight"],
                "height": row["height"],
                "bmi": row["bmi"],
                "created_at": row["created_at"],
            }
            for row in rows
        ]
    except sqlite3.Error as error:
        print(f"Ошибка чтения из SQLite: {error}")
        return []


def clear_user_data(user_id) -> bool:
    uid = str(user_id)
    try:
        init_db()
        with _connect() as conn:
            cur = conn.execute(
                "DELETE FROM progress WHERE user_id = ?",
                (uid,),
            )
            conn.commit()
            return cur.rowcount > 0
    except sqlite3.Error as error:
        print(f"Ошибка очистки данных в SQLite: {error}")
        return False


def load_data() -> dict:
    """Совместимость со старым интерфейсом."""
    init_db()
    data = {}
    try:
        with _connect() as conn:
            rows = conn.execute(
                """
                SELECT user_id, weight, height, bmi, created_at
                FROM progress
                ORDER BY id ASC
                """
            ).fetchall()
        for row in rows:
            data.setdefault(row["user_id"], []).append(
                {
                    "weight": row["weight"],
                    "height": row["height"],
                    "bmi": row["bmi"],
                    "created_at": row["created_at"],
                }
            )
    except sqlite3.Error as error:
        print(f"Ошибка загрузки из SQLite: {error}")
    return data


def save_data(data: dict) -> bool:
    """Совместимость со старым интерфейсом: перезаписывает таблицу progress."""
    if not isinstance(data, dict):
        return False
    now = datetime.now(timezone.utc).isoformat()
    try:
        init_db()
        with _connect() as conn:
            conn.execute("DELETE FROM progress")
            for user_id, records in data.items():
                if not isinstance(records, list):
                    continue
                uid = str(user_id)
                has_valid = False
                for rec in records:
                    if not isinstance(rec, dict):
                        continue
                    if not all(k in rec for k in ("weight", "height", "bmi")):
                        continue
                    w = float(rec["weight"])
                    h = float(rec["height"])
                    b = float(rec["bmi"])
                    if not has_valid:
                        _ensure_user(conn, uid)
                        has_valid = True
                    created_at = str(rec.get("created_at") or now)
                    conn.execute(
                        """
                        INSERT INTO progress (user_id, weight, height, bmi, created_at)
                        VALUES (?, ?, ?, ?, ?)
                        """,
                        (uid, w, h, b, created_at),
                    )
            conn.commit()
        return True
    except (sqlite3.Error, TypeError, ValueError) as error:
        print(f"Ошибка сохранения в SQLite: {error}")
        return False