"""SQLite event log, shared by the coop system and the dashboard."""
import os
import sqlite3
from contextlib import closing
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "coop_log.db")

# Event names the dashboard looks for
MOTION_EVENT = "Motion Detected"
COUNT_EVENT = "Chicken Count"


def _connect():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.execute(
        """CREATE TABLE IF NOT EXISTS logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT,
            event TEXT,
            context TEXT
        )"""
    )
    return conn


def log_event(event, context=""):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with closing(_connect()) as conn, conn:
        conn.execute(
            "INSERT INTO logs (timestamp, event, context) VALUES (?, ?, ?)",
            (now, event, str(context)),
        )


def fetch_events(event):
    """Return (timestamp, context) rows for one event type, oldest first."""
    with closing(_connect()) as conn:
        return conn.execute(
            "SELECT timestamp, context FROM logs WHERE event = ? ORDER BY id", (event,)
        ).fetchall()
