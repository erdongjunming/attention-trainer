"""
本地 SQLite 数据库 — 游戏成绩记录
"""
import sqlite3
import json
import os

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "records.db")


def get_connection():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            game_name TEXT NOT NULL,
            game_key TEXT NOT NULL,
            difficulty TEXT NOT NULL,
            round_num INTEGER NOT NULL,
            score REAL NOT NULL,
            accuracy REAL,
            reaction_time REAL,
            details TEXT,
            created_at TEXT DEFAULT (datetime('now','localtime'))
        )
    """)
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_records_game_created "
        "ON records(game_key, created_at DESC)"
    )
    conn.commit()
    conn.close()


def save_record(game_name, game_key, difficulty, round_num, score,
                accuracy=None, reaction_time=None, details=None):
    conn = get_connection()
    conn.execute(
        """INSERT INTO records
           (game_name, game_key, difficulty, round_num, score,
            accuracy, reaction_time, details)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (game_name, game_key, difficulty, round_num, score,
         accuracy, reaction_time,
         json.dumps(details, ensure_ascii=False) if details else None),
    )
    conn.commit()
    conn.close()


def get_all_records():
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM records ORDER BY created_at DESC, id DESC"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_game_averages(game_key=None):
    """返回每个游戏 × 每个难度的平均分"""
    conn = get_connection()
    if game_key:
        rows = conn.execute(
            """SELECT game_name, game_key, difficulty,
                      AVG(score) as avg_score,
                      AVG(accuracy) as avg_acc,
                      AVG(reaction_time) as avg_rt,
                      COUNT(*) as count
               FROM records
               WHERE game_key = ?
               GROUP BY game_key, difficulty
               ORDER BY game_key, difficulty""",
            (game_key,),
        ).fetchall()
    else:
        rows = conn.execute(
            """SELECT game_name, game_key, difficulty,
                      AVG(score) as avg_score,
                      AVG(accuracy) as avg_acc,
                      AVG(reaction_time) as avg_rt,
                      COUNT(*) as count
               FROM records
               GROUP BY game_key, difficulty
               ORDER BY game_key, difficulty"""
        ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_game_best(game_key, difficulty):
    conn = get_connection()
    row = conn.execute(
        """SELECT MAX(score) as best FROM records
           WHERE game_key = ? AND difficulty = ?""",
        (game_key, difficulty),
    ).fetchone()
    conn.close()
    return row["best"] if row else None


def get_summary_stats():
    conn = get_connection()
    row = conn.execute(
        """SELECT COUNT(*) AS sessions,
                  COUNT(DISTINCT game_key) AS games,
                  AVG(score) AS avg_score,
                  MAX(score) AS best_score
           FROM records"""
    ).fetchone()
    conn.close()
    return dict(row)


def clear_records(game_key=None):
    conn = get_connection()
    if game_key:
        conn.execute("DELETE FROM records WHERE game_key = ?", (game_key,))
    else:
        conn.execute("DELETE FROM records")
    conn.commit()
    conn.close()
