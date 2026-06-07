"""
database.py — SQLite persistence layer (single source of truth)
All DB calls go through here. Zero new dependencies (sqlite3 is built-in).
"""

import sqlite3
import os
from datetime import datetime, date, timedelta

DB_PATH = os.path.join(os.path.dirname(__file__), "learning_tracker.db")




def _connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn




def init_db():
    conn = _connect()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS learning_paths (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            topic       TEXT    NOT NULL,
            level       TEXT    NOT NULL DEFAULT 'Beginner',
            duration    TEXT    NOT NULL DEFAULT '30 days',
            path_text   TEXT    NOT NULL,
            created_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
        );

        CREATE TABLE IF NOT EXISTS progress (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            path_id         INTEGER NOT NULL,
            main_topic_idx  INTEGER NOT NULL,
            main_topic_name TEXT    NOT NULL,
            subtopic_idx    INTEGER NOT NULL,
            subtopic_name   TEXT    NOT NULL,
            is_done         INTEGER NOT NULL DEFAULT 0,
            completed_at    TEXT,
            FOREIGN KEY (path_id) REFERENCES learning_paths(id) ON DELETE CASCADE,
            UNIQUE (path_id, main_topic_idx, subtopic_idx)
        );

        CREATE TABLE IF NOT EXISTS study_log (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            path_id     INTEGER,
            logged_date TEXT    NOT NULL,
            UNIQUE (logged_date)
        );

        CREATE TABLE IF NOT EXISTS quiz_sessions (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            path_id         INTEGER NOT NULL,
            main_topic_idx  INTEGER NOT NULL,
            subtopic_idx    INTEGER NOT NULL,
            subtopic_name   TEXT    NOT NULL,
            task_type       TEXT    NOT NULL,
            subject         TEXT    NOT NULL,
            questions_json  TEXT    NOT NULL,
            answers_json    TEXT,
            score           INTEGER,
            feedback_json   TEXT,
            completed_at    TEXT,
            created_at      TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
            FOREIGN KEY (path_id) REFERENCES learning_paths(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS submissions (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            path_id         INTEGER,
            subject         TEXT    NOT NULL,
            assignment_type TEXT    NOT NULL DEFAULT 'Assignment',
            file_name       TEXT    NOT NULL,
            file_type       TEXT    NOT NULL DEFAULT 'text/plain',
            score           INTEGER,
            grade           TEXT,
            feedback_json   TEXT,
            reviewed_at     TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
            FOREIGN KEY (path_id) REFERENCES learning_paths(id) ON DELETE SET NULL
        );
    """)
    conn.commit()
    conn.close()




def save_learning_path(topic, path_text, level="Beginner", duration="30 days"):
    conn = _connect()
    c = conn.cursor()
    c.execute(
        "INSERT INTO learning_paths (topic, level, duration, path_text) VALUES (?, ?, ?, ?)",
        (topic.strip(), level, duration, path_text),
    )
    path_id = c.lastrowid
    conn.commit()
    conn.close()
    return path_id


def get_all_paths():
    conn = _connect()
    rows = conn.execute(
        "SELECT id, topic, level, duration, created_at FROM learning_paths ORDER BY created_at DESC"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_path_by_id(path_id):
    conn = _connect()
    row = conn.execute("SELECT * FROM learning_paths WHERE id = ?", (path_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def delete_path(path_id):
    conn = _connect()
    conn.execute("DELETE FROM learning_paths WHERE id = ?", (path_id,))
    conn.execute("DELETE FROM progress WHERE path_id = ?", (path_id,))
    conn.execute("DELETE FROM quiz_sessions WHERE path_id = ?", (path_id,))
    conn.commit()
    conn.close()



def upsert_subtopic_progress(path_id, main_idx, main_name, sub_idx, sub_name, is_done):
    conn = _connect()
    completed_at = datetime.now().isoformat() if is_done else None
    conn.execute(
        """
        INSERT INTO progress
            (path_id, main_topic_idx, main_topic_name, subtopic_idx, subtopic_name, is_done, completed_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(path_id, main_topic_idx, subtopic_idx)
        DO UPDATE SET is_done=excluded.is_done, completed_at=excluded.completed_at
        """,
        (path_id, main_idx, main_name, sub_idx, sub_name, int(is_done), completed_at),
    )
    if is_done:
        conn.execute(
            "INSERT OR IGNORE INTO study_log (path_id, logged_date) VALUES (?, ?)",
            (path_id, date.today().isoformat()),
        )
    conn.commit()
    conn.close()


def get_progress_for_path(path_id):
    conn = _connect()
    rows = conn.execute("SELECT * FROM progress WHERE path_id = ?", (path_id,)).fetchall()
    conn.close()
    return {(r["main_topic_idx"], r["subtopic_idx"]): dict(r) for r in rows}


# ─────────────────────────────────────────────────────────────────
# Streak & study log
# ─────────────────────────────────────────────────────────────────

def get_streak():
    conn = _connect()
    rows = conn.execute(
        "SELECT DISTINCT logged_date FROM study_log ORDER BY logged_date DESC"
    ).fetchall()
    conn.close()
    if not rows:
        return 0
    date_set = {r[0] for r in rows}
    today    = date.today()
    start    = today if today.isoformat() in date_set else today - timedelta(days=1)
    if start.isoformat() not in date_set:
        return 0
    streak, current = 0, start
    while current.isoformat() in date_set:
        streak  += 1
        current -= timedelta(days=1)
    return streak


def get_study_dates():
    conn = _connect()
    rows = conn.execute(
        "SELECT DISTINCT logged_date FROM study_log ORDER BY logged_date"
    ).fetchall()
    conn.close()
    return [r[0] for r in rows]


def get_total_study_days():
    conn = _connect()
    count = conn.execute(
        "SELECT COUNT(DISTINCT logged_date) FROM study_log"
    ).fetchone()[0]
    conn.close()
    return count


# ─────────────────────────────────────────────────────────────────
# Quiz sessions
# ─────────────────────────────────────────────────────────────────

def create_quiz_session(path_id, main_topic_idx, subtopic_idx,
                        subtopic_name, task_type, subject, questions_json):
    conn = _connect()
    c = conn.cursor()
    c.execute(
        """INSERT INTO quiz_sessions
           (path_id, main_topic_idx, subtopic_idx, subtopic_name, task_type, subject, questions_json)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (path_id, main_topic_idx, subtopic_idx, subtopic_name, task_type, subject, questions_json),
    )
    session_id = c.lastrowid
    conn.commit()
    conn.close()
    return session_id


def complete_quiz_session(session_id, answers_json, score, feedback_json, path_id):
    conn = _connect()
    conn.execute(
        """UPDATE quiz_sessions
           SET answers_json=?, score=?, feedback_json=?, completed_at=datetime('now','localtime')
           WHERE id=?""",
        (answers_json, score, feedback_json, session_id),
    )
    conn.execute(
        "INSERT OR IGNORE INTO study_log (path_id, logged_date) VALUES (?, ?)",
        (path_id, date.today().isoformat()),
    )
    conn.commit()
    conn.close()


def get_quiz_history(path_id, limit=10):
    conn = _connect()
    rows = conn.execute(
        """SELECT id, subtopic_name, task_type, subject, score, completed_at, created_at
           FROM quiz_sessions
           WHERE path_id=? AND completed_at IS NOT NULL
           ORDER BY completed_at DESC LIMIT ?""",
        (path_id, limit),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_quiz_stats(path_id):
    conn = _connect()
    row = conn.execute(
        """SELECT COUNT(*) AS total,
                  ROUND(AVG(score),1) AS avg_score,
                  MAX(score) AS best_score
           FROM quiz_sessions
           WHERE path_id=? AND completed_at IS NOT NULL""",
        (path_id,),
    ).fetchone()
    conn.close()
    return dict(row) if row else {"total": 0, "avg_score": 0, "best_score": 0}


# ─────────────────────────────────────────────────────────────────
# Submissions (Phase 3)
# ─────────────────────────────────────────────────────────────────

def save_submission(subject, assignment_type, file_name, file_type,
                    score, grade, feedback_json, path_id=None):
    """Persist an AI-reviewed file submission. Returns the new row id."""
    conn = _connect()
    c = conn.cursor()
    c.execute(
        """INSERT INTO submissions
           (path_id, subject, assignment_type, file_name, file_type, score, grade, feedback_json)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (path_id, subject, assignment_type, file_name, file_type, score, grade, feedback_json),
    )
    sub_id = c.lastrowid
    # Also log as a study day
    conn.execute(
        "INSERT OR IGNORE INTO study_log (path_id, logged_date) VALUES (?, ?)",
        (path_id, date.today().isoformat()),
    )
    conn.commit()
    conn.close()
    return sub_id


def get_submissions(path_id=None, limit=20):
    """Return recent submissions, newest first. Optionally filter by path."""
    conn = _connect()
    if path_id:
        rows = conn.execute(
            """SELECT id, subject, assignment_type, file_name, file_type,
                      score, grade, reviewed_at
               FROM submissions WHERE path_id=?
               ORDER BY reviewed_at DESC LIMIT ?""",
            (path_id, limit),
        ).fetchall()
    else:
        rows = conn.execute(
            """SELECT id, subject, assignment_type, file_name, file_type,
                      score, grade, reviewed_at
               FROM submissions
               ORDER BY reviewed_at DESC LIMIT ?""",
            (limit,),
        ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_submission_by_id(sub_id):
    """Return a single submission with full feedback JSON."""
    conn = _connect()
    row = conn.execute(
        "SELECT * FROM submissions WHERE id=?", (sub_id,)
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def get_submission_stats():
    """Aggregate stats across all submissions."""
    conn = _connect()
    row = conn.execute(
        """SELECT COUNT(*) AS total,
                  ROUND(AVG(score),1) AS avg_score,
                  MAX(score) AS best_score
           FROM submissions WHERE score IS NOT NULL"""
    ).fetchone()
    conn.close()
    return dict(row) if row else {"total": 0, "avg_score": 0, "best_score": 0}
