"""Tests for the SQLite storage layer."""

import sys
from pathlib import Path

# Ensure project root is on sys.path so 'src' package can be imported.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import sqlite3

import pytest

from src.storage import (
    init_db,
    get_connection,
    insert_frame,
    get_frames,
    get_frame,
    insert_detected_object,
    get_objects,
    get_objects_for_frame,
    insert_event,
    get_events,
    get_event,
    insert_alert,
    get_alerts,
    get_alert,
    get_alerts_for_event,
)


@pytest.fixture
def clean_db(tmp_path, monkeypatch):
    """Point the storage layer at a temporary SQLite file and init the schema."""
    db_path = tmp_path / "test_drone_security.db"
    monkeypatch.setattr("src.storage.DB_PATH", db_path)
    init_db()
    yield db_path


def test_init_db_creates_all_tables(clean_db):
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
    names = {row["name"] for row in rows}
    assert {"frames", "detected_objects", "events", "alerts"} <= names


def test_insert_and_retrieve_frame(clean_db):
    frame = insert_frame(frame_number=1, description="Start of video")
    assert frame is not None
    assert frame["frame_id"] is not None
    assert frame["frame_number"] == 1

    frames = get_frames()
    assert len(frames) == 1
    assert frames[0]["frame_id"] == frame["frame_id"]

    got = get_frame(frame["frame_id"])
    assert got is not None
    assert got["description"] == "Start of video"


def test_insert_detected_object_and_retrieve(clean_db):
    frame = insert_frame(frame_number=1, description="Frame 1")
    obj = insert_detected_object(
        frame_id=frame["frame_id"], object_type="person", confidence=0.9
    )
    assert obj is not None
    assert obj["object_type"] == "person"

    objs = get_objects(frame_id=frame["frame_id"])
    assert len(objs) == 1
    assert objs[0]["object_type"] == "person"

    assert len(get_objects()) == 1
    assert len(get_objects_for_frame(frame["frame_id"])) == 1


def test_foreign_keys_are_enforced(clean_db):
    with get_connection() as conn:
        with pytest.raises(sqlite3.IntegrityError):
            insert_detected_object(frame_id=99999, object_type="person")


def test_event_and_alert_relationship(clean_db):
    event = insert_event(
        description="Person near gate", severity="high", status="open"
    )
    alert = insert_alert(
        event_id=event["event_id"],
        alert_type="suspicious",
        message="Person detected near gate",
    )
    assert alert is not None
    assert alert["event_id"] == event["event_id"]

    alerts = get_alerts_for_event(event["event_id"])
    assert len(alerts) == 1
    assert alerts[0]["alert_type"] == "suspicious"

    got_alert = get_alert(alert["alert_id"])
    assert got_alert is not None
    assert got_alert["message"] == "Person detected near gate"


def test_alert_without_event_allowed(clean_db):
    alert = insert_alert(alert_type="info", message="Alert without event")
    assert alert is not None
    assert alert["event_id"] is None

    all_alerts = get_alerts()
    assert len(all_alerts) == 1


def test_event_crud(clean_db):
    event = insert_event(description="Vehicle entered property", severity="medium")
    assert event is not None

    events = get_events()
    assert len(events) == 1

    got = get_event(event["event_id"])
    assert got is not None
    assert got["severity"] == "medium"
