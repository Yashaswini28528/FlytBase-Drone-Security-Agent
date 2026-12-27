"""SQLite storage layer for the FlytBase Drone Security Analyst Agent.

This module provides database initialization (schema creation) and simple
CRUD functions for frames, detected objects, events, and alerts.
"""

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from .config import DB_PATH as _DEFAULT_DB_PATH

# Database path; can be overridden (e.g., in tests).
DB_PATH = _DEFAULT_DB_PATH

# ---------------------------------------------------------------------------
# Schema
# ---------------------------------------------------------------------------

SCHEMA = """
CREATE TABLE IF NOT EXISTS frames (
    frame_id INTEGER PRIMARY KEY AUTOINCREMENT,
    frame_number INTEGER NOT NULL,
    timestamp TEXT NOT NULL,
    description TEXT NOT NULL,
    telemetry_json TEXT
);

CREATE TABLE IF NOT EXISTS detected_objects (
    object_id INTEGER PRIMARY KEY AUTOINCREMENT,
    frame_id INTEGER NOT NULL,
    object_type TEXT NOT NULL,
    confidence REAL,
    bbox_x REAL,
    bbox_y REAL,
    bbox_w REAL,
    bbox_h REAL,
    description TEXT,
    FOREIGN KEY (frame_id) REFERENCES frames(frame_id)
);

CREATE TABLE IF NOT EXISTS events (
    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    description TEXT NOT NULL,
    severity TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'open'
);

CREATE TABLE IF NOT EXISTS alerts (
    alert_id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id INTEGER,
    timestamp TEXT NOT NULL,
    alert_type TEXT NOT NULL,
    message TEXT NOT NULL,
    resolved INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (event_id) REFERENCES events(event_id)
);
"""


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def now_iso() -> str:
    """Return the current UTC time as an ISO-8601 string."""
    return datetime.now(timezone.utc).isoformat()


@contextmanager
def get_connection():
    """Yield a sqlite3 connection with Row access and foreign keys enabled."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
    finally:
        conn.close()


def init_db() -> None:
    """Create all tables if they do not exist."""
    with get_connection() as conn:
        conn.executescript(SCHEMA)
        conn.commit()


def _row_to_dict(row: Optional[sqlite3.Row]) -> Optional[Dict[str, Any]]:
    if row is None:
        return None
    return {key: row[key] for key in row.keys()}



# ---------------------------------------------------------------------------
# CRUD: frames
# ---------------------------------------------------------------------------

def insert_frame(frame_number, timestamp=None, description="", telemetry_json=None):
    """Insert a frame record and return it with its generated id."""
    if timestamp is None:
        timestamp = now_iso()
    with get_connection() as conn:
        cursor = conn.execute(
            "INSERT INTO frames (frame_number, timestamp, description, telemetry_json) "
            "VALUES (?, ?, ?, ?)",
            (frame_number, timestamp, description, telemetry_json),
        )
        conn.commit()
        row = conn.execute(
            "SELECT * FROM frames WHERE frame_id = ?", (cursor.lastrowid,)
        ).fetchone()
        return _row_to_dict(row)


def get_frames():
    """Return all frames ordered by id."""
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM frames ORDER BY frame_id").fetchall()
        return [_row_to_dict(r) for r in rows]


def get_frame(frame_id):
    """Return a single frame by id, or None if not found."""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM frames WHERE frame_id = ?", (frame_id,)
        ).fetchone()
        return _row_to_dict(row)


# ---------------------------------------------------------------------------
# CRUD: detected_objects
# ---------------------------------------------------------------------------

def insert_detected_object(frame_id, object_type, confidence=None, bbox_x=None,
                           bbox_y=None, bbox_w=None, bbox_h=None, description=None):
    """Insert a detected object linked to a frame; return it with its id."""
    with get_connection() as conn:
        cursor = conn.execute(
            "INSERT INTO detected_objects "
            "(frame_id, object_type, confidence, bbox_x, bbox_y, bbox_w, bbox_h, description) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (frame_id, object_type, confidence, bbox_x, bbox_y, bbox_w, bbox_h, description),
        )
        conn.commit()
        row = conn.execute(
            "SELECT * FROM detected_objects WHERE object_id = ?", (cursor.lastrowid,)
        ).fetchone()
        return _row_to_dict(row)


def get_objects(frame_id=None):
    """Return detected objects, optionally filtered by frame id."""
    query = "SELECT * FROM detected_objects"
    params = ()
    if frame_id is not None:
        query += " WHERE frame_id = ?"
        params = (frame_id,)
    with get_connection() as conn:
        rows = conn.execute(query + " ORDER BY object_id", params).fetchall()
        return [_row_to_dict(r) for r in rows]


def get_objects_for_frame(frame_id):
    """Convenience: return detected objects for a given frame."""
    return get_objects(frame_id=frame_id)

# ---------------------------------------------------------------------------
# CRUD: events
# ---------------------------------------------------------------------------

def insert_event(timestamp=None, description="", severity="low", status="open"):
    """Insert an event record and return it with its generated id."""
    if timestamp is None:
        timestamp = now_iso()
    with get_connection() as conn:
        cursor = conn.execute(
            "INSERT INTO events (timestamp, description, severity, status) "
            "VALUES (?, ?, ?, ?)",
            (timestamp, description, severity, status),
        )
        conn.commit()
        row = conn.execute(
            "SELECT * FROM events WHERE event_id = ?", (cursor.lastrowid,)
        ).fetchone()
        return _row_to_dict(row)


def get_events():
    """Return all events ordered by id."""
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM events ORDER BY event_id").fetchall()
        return [_row_to_dict(r) for r in rows]


def get_event(event_id):
    """Return a single event by id, or None if not found."""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM events WHERE event_id = ?", (event_id,)
        ).fetchone()
        return _row_to_dict(row)


# ---------------------------------------------------------------------------
# CRUD: alerts
# ---------------------------------------------------------------------------

def insert_alert(event_id=None, timestamp=None, alert_type="", message="", resolved=False):
    """Insert an alert record linked to an optional event; return its id."""
    if timestamp is None:
        timestamp = now_iso()
    with get_connection() as conn:
        cursor = conn.execute(
            "INSERT INTO alerts (event_id, timestamp, alert_type, message, resolved) "
            "VALUES (?, ?, ?, ?, ?)",
            (event_id, timestamp, alert_type, message, 1 if resolved else 0),
        )
        conn.commit()
        row = conn.execute(
            "SELECT * FROM alerts WHERE alert_id = ?", (cursor.lastrowid,)
        ).fetchone()
        return _row_to_dict(row)


def get_alerts():
    """Return all alerts ordered by id."""
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM alerts ORDER BY alert_id").fetchall()
        return [_row_to_dict(r) for r in rows]


def get_alert(alert_id):
    """Return a single alert by id, or None if not found."""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM alerts WHERE alert_id = ?", (alert_id,)
        ).fetchone()
        return _row_to_dict(row)


def get_alerts_for_event(event_id):
    """Return alerts linked to a given event."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM alerts WHERE event_id = ? ORDER BY alert_id", (event_id,)
        ).fetchall()
        return [_row_to_dict(r) for r in rows]
