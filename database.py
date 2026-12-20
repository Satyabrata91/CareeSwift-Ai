import hashlib
import hmac
import json
import os
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterator


DATABASE_PATH = Path(
    os.environ.get(
        "CAREE_DB_PATH",
        str(Path(__file__).resolve().parent / "data" / "careeswift.sqlite3"),
    )
)
SESSION_COOKIE = "careeswift_session"
SESSION_TTL = timedelta(days=7)
DATA_RETENTION = timedelta(days=365)
PASSWORD_ITERATIONS = 310_000


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def timestamp(value: datetime | None = None) -> str:
    return (value or utc_now()).isoformat(timespec="microseconds")


@contextmanager
def connection() -> Iterator[sqlite3.Connection]:
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DATABASE_PATH, timeout=10)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    db.execute("PRAGMA busy_timeout = 10000")
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def initialize_database() -> None:
    with connection() as db:
        db.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                password_salt TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                consent_at TEXT NOT NULL,
                created_at TEXT NOT NULL,
                last_activity_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS sessions (
                token_hash TEXT PRIMARY KEY,
                user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
                role TEXT NOT NULL CHECK (role IN ('user', 'admin')),
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS activity_events (
                id INTEGER PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                event_type TEXT NOT NULL,
                occurred_at TEXT NOT NULL,
                details_json TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS activity_user_time
                ON activity_events(user_id, occurred_at DESC);
            CREATE TABLE IF NOT EXISTS recommendation_runs (
                id INTEGER PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                created_at TEXT NOT NULL,
                stream TEXT NOT NULL,
                profile_json TEXT NOT NULL,
                quiz_answers_json TEXT NOT NULL,
                knowledge_score INTEGER NOT NULL,
                options_json TEXT NOT NULL,
                recommendations_json TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS recommendations_user_time
                ON recommendation_runs(user_id, created_at DESC);
            """
        )
        cutoff = timestamp(utc_now() - DATA_RETENTION)
        db.execute(
            "DELETE FROM users WHERE last_activity_at < ?",
            (cutoff,),
        )
        db.execute("DELETE FROM sessions WHERE expires_at < ?", (timestamp(),))


def hash_password(password: str, salt: bytes | None = None) -> tuple[str, str]:
    salt = salt or secrets.token_bytes(16)
    password_hash = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PASSWORD_ITERATIONS
    )
    return salt.hex(), password_hash.hex()


def verify_password(password: str, salt_hex: str, expected_hash: str) -> bool:
    salt = bytes.fromhex(salt_hex)
    _, actual_hash = hash_password(password, salt)
    return hmac.compare_digest(actual_hash, expected_hash)


def create_user(name: str, email: str, password: str, consent_at: str) -> dict[str, Any]:
    salt, password_hash = hash_password(password)
    created_at = timestamp()
    with connection() as db:
        cursor = db.execute(
            """
            INSERT INTO users
                (name, email, password_salt, password_hash, consent_at, created_at, last_activity_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (name, email, salt, password_hash, consent_at, created_at, created_at),
        )
        return {
            "id": cursor.lastrowid,
            "name": name,
            "email": email,
            "created_at": created_at,
            "role": "user",
        }


def get_user_by_email(email: str) -> sqlite3.Row | None:
    with connection() as db:
        return db.execute(
            "SELECT * FROM users WHERE email = ? COLLATE NOCASE", (email,)
        ).fetchone()


def issue_session(user_id: int | None, role: str) -> str:
    token = secrets.token_urlsafe(32)
    now = utc_now()
    with connection() as db:
        db.execute(
            "INSERT INTO sessions(token_hash, user_id, role, created_at, expires_at) VALUES (?, ?, ?, ?, ?)",
            (
                hashlib.sha256(token.encode("utf-8")).hexdigest(),
                user_id,
                role,
                timestamp(now),
                timestamp(now + SESSION_TTL),
            ),
        )
    return token


def get_session(token: str | None) -> dict[str, Any] | None:
    if not token:
        return None
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    with connection() as db:
        row = db.execute(
            """
            SELECT s.role, s.user_id, u.name, u.email
            FROM sessions s
            LEFT JOIN users u ON u.id = s.user_id
            WHERE s.token_hash = ? AND s.expires_at > ?
            """,
            (token_hash, timestamp()),
        ).fetchone()
    if row is None:
        return None
    return {
        "id": row["user_id"],
        "name": row["name"] or "Administrator",
        "email": row["email"],
        "role": row["role"],
    }


def revoke_session(token: str | None) -> None:
    if not token:
        return
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    with connection() as db:
        db.execute("DELETE FROM sessions WHERE token_hash = ?", (token_hash,))


def log_activity(user_id: int, event_type: str, details: dict[str, Any]) -> None:
    now = timestamp()
    with connection() as db:
        db.execute(
            """
            INSERT INTO activity_events(user_id, event_type, occurred_at, details_json)
            VALUES (?, ?, ?, ?)
            """,
            (user_id, event_type, now, json.dumps(details, separators=(",", ":"))),
        )
        db.execute("UPDATE users SET last_activity_at = ? WHERE id = ?", (now, user_id))


def record_recommendation(
    user_id: int,
    profile: dict[str, Any],
    quiz_answers: dict[str, str],
    options: dict[str, Any],
    recommendations: list[dict[str, Any]],
) -> int:
    now = timestamp()
    knowledge_score = int(profile.get("knowledge_score") or 0)
    with connection() as db:
        cursor = db.execute(
            """
            INSERT INTO recommendation_runs
                (user_id, created_at, stream, profile_json, quiz_answers_json,
                 knowledge_score, options_json, recommendations_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                now,
                profile["stream"],
                json.dumps(profile, separators=(",", ":")),
                json.dumps(quiz_answers, separators=(",", ":")),
                knowledge_score,
                json.dumps(options, separators=(",", ":")),
                json.dumps(recommendations, separators=(",", ":")),
            ),
        )
        run_id = int(cursor.lastrowid)
        db.execute(
            """
            INSERT INTO activity_events(user_id, event_type, occurred_at, details_json)
            VALUES (?, 'recommendations_generated', ?, ?)
            """,
            (
                user_id,
                now,
                json.dumps(
                    {
                        "recommendation_run_id": run_id,
                        "stream": profile["stream"],
                        "quiz_completed": bool(profile.get("knowledge_completed")),
                        "knowledge_score": knowledge_score,
                    },
                    separators=(",", ":"),
                ),
            ),
        )
        if profile.get("knowledge_completed"):
            db.execute(
                """
                INSERT INTO activity_events(user_id, event_type, occurred_at, details_json)
                VALUES (?, 'quiz_completed', ?, ?)
                """,
                (
                    user_id,
                    now,
                    json.dumps(
                        {
                            "score": knowledge_score,
                            "answers": quiz_answers,
                        },
                        separators=(",", ":"),
                    ),
                ),
            )
        db.execute("UPDATE users SET last_activity_at = ? WHERE id = ?", (now, user_id))
    return run_id


def get_admin_users() -> list[dict[str, Any]]:
    with connection() as db:
        rows = db.execute(
            """
            SELECT u.id, u.name, u.email, u.consent_at, u.created_at, u.last_activity_at,
                   COUNT(DISTINCT e.id) AS activity_count,
                   COUNT(DISTINCT r.id) AS recommendation_count
            FROM users u
            LEFT JOIN activity_events e ON e.user_id = u.id
            LEFT JOIN recommendation_runs r ON r.user_id = u.id
            GROUP BY u.id
            ORDER BY u.created_at DESC
            """
        ).fetchall()
    return [dict(row) for row in rows]


def get_admin_user_detail(user_id: int) -> dict[str, Any] | None:
    with connection() as db:
        user = db.execute(
            """
            SELECT id, name, email, consent_at, created_at, last_activity_at
            FROM users WHERE id = ?
            """,
            (user_id,),
        ).fetchone()
        if user is None:
            return None
        events = db.execute(
            """
            SELECT event_type, occurred_at, details_json
            FROM activity_events WHERE user_id = ?
            ORDER BY occurred_at DESC, id DESC LIMIT 200
            """,
            (user_id,),
        ).fetchall()
        runs = db.execute(
            """
            SELECT id, created_at, stream, profile_json, quiz_answers_json,
                   knowledge_score, options_json, recommendations_json
            FROM recommendation_runs WHERE user_id = ?
            ORDER BY created_at DESC, id DESC LIMIT 100
            """,
            (user_id,),
        ).fetchall()
    return {
        "user": dict(user),
        "events": [
            {
                "event_type": row["event_type"],
                "occurred_at": row["occurred_at"],
                "details": json.loads(row["details_json"]),
            }
            for row in events
        ],
        "recommendations": [
            {
                "id": row["id"],
                "created_at": row["created_at"],
                "stream": row["stream"],
                "profile": json.loads(row["profile_json"]),
                "quiz_answers": json.loads(row["quiz_answers_json"]),
                "knowledge_score": row["knowledge_score"],
                "options": json.loads(row["options_json"]),
                "recommendations": json.loads(row["recommendations_json"]),
            }
            for row in runs
        ],
    }
