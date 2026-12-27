"""Tests for the frame processor and object extraction module."""

import sys
from pathlib import Path

# Ensure project root is on sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest

from src.frame_processor import extract_objects_from_description, process_frames
from src.simulator import seed_simulated_session
from src.storage import init_db, get_objects


@pytest.fixture
def temp_processor_db(tmp_path, monkeypatch):
    """Create an independent temporary database fixture for frame processor tests."""
    db_path = tmp_path / "processor_test.db"
    monkeypatch.setattr("src.storage.DB_PATH", db_path)
    init_db()
    return db_path


def test_extract_objects_from_description():
    # Test person detection
    desc_person = "Drone patrol: A person detected near the main entrance gate."
    objs_person = extract_objects_from_description(desc_person)
    assert len(objs_person) == 1
    assert objs_person[0]["object_type"] == "person"
    assert objs_person[0]["confidence"] > 0.0

    # Test vehicle detection
    desc_vehicle = "Drone patrol: A vehicle parked near the restricted loading area."
    objs_vehicle = extract_objects_from_description(desc_vehicle)
    assert len(objs_vehicle) == 1
    assert objs_vehicle[0]["object_type"] == "vehicle"

    # Test both / person near vehicle
    desc_both = "Drone patrol: A person standing next to a vehicle near the perimeter."
    objs_both = extract_objects_from_description(desc_both)
    assert len(objs_both) == 2
    types = {o["object_type"] for o in objs_both}
    assert types == {"person", "vehicle"}

    # Test secure dock (no objects)
    desc_none = "Docked drone status check: property secure, no person detected."
    objs_none = extract_objects_from_description(desc_none)
    assert len(objs_none) == 0


def test_process_frames_and_deduplication(temp_processor_db):
    # Seed simulated session (stores 4 frames with telemetry and descriptions)
    seed_simulated_session()

    # First run of processing should extract and store objects
    inserted_first = process_frames()
    # Frame 1: none
    # Frame 2: person (1)
    # Frame 3: vehicle (1)
    # Frame 4: person, vehicle (2)
    # Total expected inserted = 4 objects across the frames
    assert len(inserted_first) == 4

    all_objs_after_first = get_objects()
    assert len(all_objs_after_first) == 4

    # Second run of processing should NOT create duplicate records (idempotent)
    inserted_second = process_frames()
    assert len(inserted_second) == 0

    all_objs_after_second = get_objects()
    assert len(all_objs_after_second) == 4
