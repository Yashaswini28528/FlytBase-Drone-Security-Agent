"""Tests for the drone simulator and its storage integration."""

import json
import sys
from pathlib import Path

# Ensure project root is on sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest

from src.simulator import (
    generate_telemetry,
    get_simulated_frames_sequence,
    seed_simulated_session,
)
from src.storage import get_frames


@pytest.fixture
def temp_simulator_db(tmp_path, monkeypatch):
    """Create an independent temporary database fixture specifically for simulator tests."""
    db_path = tmp_path / "simulator_test.db"
    monkeypatch.setattr("src.storage.DB_PATH", db_path)
    return db_path


def test_generate_telemetry():
    telemetry = generate_telemetry(1)
    assert "timestamp" in telemetry
    assert "position_x" in telemetry
    assert "position_y" in telemetry
    assert "altitude" in telemetry
    assert telemetry["altitude"] == 0.0


def test_get_simulated_frames_sequence():
    sequence = get_simulated_frames_sequence()
    assert len(sequence) == 4
    
    # Check scenario requirements
    descriptions = [f["description"] for f in sequence]
    assert any("no person detected" in d.lower() for d in descriptions)
    assert any("person detected near the main entrance" in d.lower() for d in descriptions)
    assert any("vehicle parked near the restricted" in d.lower() for d in descriptions)
    assert any("person standing next to a vehicle" in d.lower() for d in descriptions)
    
    for frame in sequence:
        assert "frame_number" in frame
        assert "timestamp" in frame
        assert "description" in frame
        assert "telemetry" in frame


def test_seed_simulated_session_storage(temp_simulator_db):
    stored_frames = seed_simulated_session()
    assert len(stored_frames) == 4

    # Retrieve from storage using storage functions
    db_frames = get_frames()
    assert len(db_frames) == 4

    for original, retrieved in zip(stored_frames, db_frames):
        assert retrieved["frame_number"] == original["frame_number"]
        assert retrieved["description"] == original["description"]
        
        # Verify telemetry json deserialization
        assert retrieved["telemetry_json"] is not None
        telemetry_data = json.loads(retrieved["telemetry_json"])
        assert "position_x" in telemetry_data
        assert "altitude" in telemetry_data
