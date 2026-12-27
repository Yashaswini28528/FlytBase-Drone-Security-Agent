"""Frame indexing and search module.

Provides simple SQLite-backed search capabilities for drone frames, supporting:
- Filtering by object type (e.g., 'person', 'vehicle').
- Filtering by a time range (start time and end time).
- Combined filters.
- Safe telemetry JSON deserialization and deduplication.
"""

import json
from typing import Any, Dict, List, Optional

from src.storage import get_connection, get_objects_for_frame


def search_frames(
    object_type: Optional[str] = None,
    start_time: Optional[str] = None,
    end_time: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Search stored drone frames by optional object type and time range.
    
    Clarifications:
    - Each matching frame appears only once (deduplicated).
    - Supports all optional filter combinations (none, time only, object only, both).
    - Safely parses telemetry JSON (handles missing/corrupt JSON gracefully).
    - Returns frame details, parsed telemetry, and all detected objects for each frame.
    """
    # Build base query
    query = "SELECT DISTINCT f.* FROM frames f"
    params: List[Any] = []
    joins = []
    wheres = []

    # If object type filter is requested, join detected_objects
    if object_type:
        joins.append("JOIN detected_objects d ON f.frame_id = d.frame_id")
        wheres.append("LOWER(d.object_type) = LOWER(?)")
        params.append(object_type.strip())

    # Time range filters (ISO-8601 strings sort chronologically in SQLite)
    if start_time:
        wheres.append("f.timestamp >= ?")
        params.append(start_time)

    if end_time:
        wheres.append("f.timestamp <= ?")
        params.append(end_time)

    # Assemble query clauses
    if joins:
        query += " " + " ".join(joins)
    if wheres:
        query += " WHERE " + " AND ".join(wheres)

    query += " ORDER BY f.timestamp ASC, f.frame_id ASC"

    results = []
    with get_connection() as conn:
        rows = conn.execute(query, params).fetchall()
        for row in rows:
            frame_id = row["frame_id"]
            
            # Safely parse telemetry JSON
            telemetry_data = {}
            raw_telemetry = row["telemetry_json"]
            if raw_telemetry:
                try:
                    telemetry_data = json.loads(raw_telemetry)
                except (json.JSONDecodeError, TypeError):
                    telemetry_data = {"raw": raw_telemetry, "error": "Invalid JSON"}

            # Fetch all detected objects associated with this frame
            detected_objects = get_objects_for_frame(frame_id)

            results.append({
                "frame_id": frame_id,
                "frame_number": row["frame_number"],
                "timestamp": row["timestamp"],
                "description": row["description"],
                "telemetry": telemetry_data,
                "detected_objects": detected_objects,
            })

    return results
