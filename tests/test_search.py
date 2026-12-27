"""Tests for frame indexing and search."""

import sys
from pathlib import Path

# Ensure project root is on sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest

from src.frame_processor import process_frames
from src.search import search_frames
from src.simulator import seed_simulated_session
from src.storage import init_db


@pytest.fixture
def temp_search_db(tmp_path, monkeypatch):
    """Create an independent temporary database fixture for search tests."""
    db_path = tmp_path / "search_test.db"
    monkeypatch.setattr("src.storage.DB_PATH", db_path)
    init_db()
    # Seed simulation and process frames so objects are populated
    seed_simulated_session()
    process_frames()
    return db_path


def test_search_no_filters(temp_search_db):
    results = search_frames()
    # Simulated session has 4 frames
    assert len(results) == 4
    for r in results:
        assert "frame_id" in r
        assert "timestamp" in r
        assert "description" in r
        assert isinstance(r["telemetry"], dict)
        assert isinstance(r["detected_objects"], list)


def test_search_by_object_type(temp_search_db):
    # Search for 'person' -> should match Frame 2 and Frame 4
    person_results = search_frames(object_type="person")
    assert len(person_results) == 2
    for r in person_results:
        obj_types = {obj["object_type"] for obj in r["detected_objects"]}
        assert "person" in obj_types

    # Search for 'vehicle' -> should match Frame 3 and Frame 4
    vehicle_results = search_frames(object_type="vehicle")
    assert len(vehicle_results) == 2
    for r in vehicle_results:
        obj_types = {obj["object_type"] for obj in r["detected_objects"]}
        assert "vehicle" in obj_types


def test_search_by_time_range(temp_search_db):
    all_frames = search_frames()
    assert len(all_frames) == 4
    
    t1 = all_frames[0]["timestamp"]
    t2 = all_frames[1]["timestamp"]
    t4 = all_frames[3]["timestamp"]

    # Filter range covering first two frames
    range_results = search_frames(start_time=t1, end_time=t2)
    assert len(range_results) == 2
    assert range_results[0]["frame_number"] == 1
    assert range_results[1]["frame_number"] == 2


def test_search_combined_filters(temp_search_db):
    all_frames = search_frames()
    t1 = all_frames[0]["timestamp"]
    t4 = all_frames[3]["timestamp"]

    # Search for 'person' between frame 1 and frame 4 timestamps -> should match Frame 2 and 4
    combined = search_frames(object_type="person", start_time=t1, end_time=t4)
    assert len(combined) == 2
    frame_numbers = {r["frame_number"] for r in combined}
    assert frame_numbers == {2, 4}


def test_search_empty_results(temp_search_db):
    # Non-existent object type
    res_obj = search_frames(object_type="spaceship")
    assert len(res_obj) == 0

    # Time range in the past where no frames exist
    res_time = search_frames(start_time="2020-01-01T00:00:00Z", end_time="2020-01-01T01:00:00Z")
    assert len(res_time) == 0


def test_search_frame_appears_only_once(temp_search_db):
    # Frame 4 has both 'person' and 'vehicle'. Searching for 'person' should return Frame 4 exactly once.
    person_results = search_frames(object_type="person")
    frame_ids = [r["frame_id"] for r in person_results]
    assert len(frame_ids) == len(set(frame_ids))  # no duplicates
