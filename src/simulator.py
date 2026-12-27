"""Simple drone simulator for generating telemetry and text-based video frames."""

import json
from datetime import datetime, timezone
from typing import Any, Dict, List

from src.storage import insert_frame, init_db


def generate_telemetry(frame_number: int) -> Dict[str, Any]:
    """Generate simulated drone telemetry for a given frame number.
    
    Includes timestamp, 2D position (x, y), and altitude.
    """
    timestamp = datetime.now(timezone.utc).isoformat()
    
    # Simulate a docking / patrol flight path
    if frame_number == 1:
        x, y, altitude = 0.0, 0.0, 0.0  # Docked
    elif frame_number == 2:
        x, y, altitude = 10.5, 5.2, 15.0  # Patrolling near entrance
    elif frame_number == 3:
        x, y, altitude = 35.8, -12.4, 15.0  # Patrolling near restricted area
    else:
        x, y, altitude = 22.1, 8.9, 15.0  # Patrolling near perimeter / vehicle
        
    return {
        "timestamp": timestamp,
        "position_x": x,
        "position_y": y,
        "altitude": altitude,
    }


def get_simulated_frames_sequence() -> List[Dict[str, Any]]:
    """Return a predefined sequence of simulated frames with text descriptions
    and associated telemetry.
    """
    frame_descriptions = [
        "Docked drone status check: property secure, no person detected.",
        "Drone patrol: A person detected near the main entrance gate.",
        "Drone patrol: A vehicle parked near the restricted loading area.",
        "Drone patrol: A person standing next to a vehicle near the perimeter.",
    ]
    
    sequence = []
    for idx, desc in enumerate(frame_descriptions, start=1):
        telemetry = generate_telemetry(idx)
        sequence.append({
            "frame_number": idx,
            "timestamp": telemetry["timestamp"],
            "description": desc,
            "telemetry": telemetry,
        })
        
    return sequence


def seed_simulated_session() -> List[Dict[str, Any]]:
    """Initialize database and store the full simulated frame sequence.
    
    Telemetry is serialized into JSON strings for the telemetry_json column.
    """
    init_db()
    stored_frames = []
    for frame_data in get_simulated_frames_sequence():
        telemetry_json_str = json.dumps(frame_data["telemetry"])
        stored = insert_frame(
            frame_number=frame_data["frame_number"],
            timestamp=frame_data["timestamp"],
            description=frame_data["description"],
            telemetry_json=telemetry_json_str,
        )
        stored_frames.append(stored)
        
    return stored_frames
