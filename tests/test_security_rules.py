"""Tests for security rules and alert generation."""

import sys
from pathlib import Path

# Ensure project root is on sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest

from src.alert_engine import process_security_rules
from src.frame_processor import process_frames
from src.security_rules import evaluate_frame_rules
from src.simulator import seed_simulated_session
from src.storage import init_db, get_events, get_alerts


@pytest.fixture
def temp_security_db(tmp_path, monkeypatch):
    """Create an independent temporary database fixture for security rules tests."""
    db_path = tmp_path / "security_test.db"
    monkeypatch.setattr("src.storage.DB_PATH", db_path)
    init_db()
    return db_path


def test_evaluate_frame_rules_medium_severity():
    frame = {
        "frame_number": 2,
        "timestamp": "2026-12-27T10:00:00Z",
        "description": "Drone patrol: A person detected near the main entrance gate.",
    }
    objects = [{"object_type": "person", "confidence": 0.95}]
    
    matches = evaluate_frame_rules(frame, objects)
    assert len(matches) == 1
    assert matches[0]["severity"] == "medium"
    assert matches[0]["alert_type"] == "unauthorized_person_entrance"


def test_evaluate_frame_rules_high_severity_vehicle():
    frame = {
        "frame_number": 3,
        "timestamp": "2026-12-27T10:05:00Z",
        "description": "Drone patrol: A vehicle parked near the restricted loading area.",
    }
    objects = [{"object_type": "vehicle", "confidence": 0.98}]
    
    matches = evaluate_frame_rules(frame, objects)
    assert len(matches) == 1
    assert matches[0]["severity"] == "high"
    assert matches[0]["alert_type"] == "restricted_area_vehicle"


def test_evaluate_frame_rules_high_severity_perimeter():
    frame = {
        "frame_number": 4,
        "timestamp": "2026-12-27T10:10:00Z",
        "description": "Drone patrol: A person standing next to a vehicle near the perimeter.",
    }
    objects = [{"object_type": "person"}, {"object_type": "vehicle"}]
    
    matches = evaluate_frame_rules(frame, objects)
    assert len(matches) == 1
    assert matches[0]["severity"] == "high"
    assert matches[0]["alert_type"] == "person_near_vehicle_perimeter"


def test_evaluate_frame_rules_no_trigger_cooccurrence():
    # Clarification check: Person and vehicle in same frame without perimeter context should not trigger Rule 3
    frame = {
        "frame_number": 5,
        "timestamp": "2026-12-27T10:15:00Z",
        "description": "Drone patrol: A person and vehicle in an open driveway.",
    }
    objects = [{"object_type": "person"}, {"object_type": "vehicle"}]
    
    matches = evaluate_frame_rules(frame, objects)
    assert len(matches) == 0


def test_process_security_rules_and_deduplication(temp_security_db):
    # Setup full pipeline: seed simulation -> process frames (extract objects) -> process security rules
    seed_simulated_session()
    process_frames()

    # First run: should generate events and alerts
    created_first = process_security_rules()
    # Simulated session has:
    # Frame 1: Docked (no rule)
    # Frame 2: Person near entrance (Rule 1 -> medium)
    # Frame 3: Vehicle near restricted area (Rule 2 -> high)
    # Frame 4: Person standing next to vehicle near perimeter (Rule 3 -> high)
    # Total expected rules triggered = 3
    assert len(created_first) == 3

    assert len(get_events()) == 3
    assert len(get_alerts()) == 3

    # Second run: should NOT generate duplicates (deduplication)
    created_second = process_security_rules()
    assert len(created_second) == 0

    assert len(get_events()) == 3
    assert len(get_alerts()) == 3
