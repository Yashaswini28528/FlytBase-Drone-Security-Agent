"""Frame processing and object extraction module.

Parses text-based simulated frame descriptions to extract detected objects
(such as 'person' and 'vehicle') and stores them in the database using
existing storage functions, avoiding duplicate records on re-processing.
"""

import re
from typing import Any, Dict, List

from src.storage import (
    get_frames,
    get_objects_for_frame,
    insert_detected_object,
)


def extract_objects_from_description(description: str) -> List[Dict[str, Any]]:
    """Analyze a frame description text and extract detected objects.
    
    Clarification: Only extracts actual detected objects ('person' and 'vehicle').
    Locations like 'entrance', 'gate', and 'restricted loading area' provide context
    rather than being separate detected objects. Respects negative phrasing ("no person").
    """
    detected = []
    desc_lower = description.lower()
    
    # Check for person detection (ensure not negated like "no person")
    if "person" in desc_lower and "no person" not in desc_lower:
        # Determine confidence based on description phrasing
        confidence = 0.95 if "detected" in desc_lower or "standing" in desc_lower else 0.85
        detected.append({
            "object_type": "person",
            "confidence": confidence,
            "description": f"Extracted from description: '{description}'",
        })
        
    # Check for vehicle detection (ensure not negated like "no vehicle")
    if "vehicle" in desc_lower and "no vehicle" not in desc_lower:
        confidence = 0.98 if "parked" in desc_lower else 0.90
        detected.append({
            "object_type": "vehicle",
            "confidence": confidence,
            "description": f"Extracted from description: '{description}'",
        })
        
    return detected


def process_frames() -> List[Dict[str, Any]]:
    """Process all stored frames, extracting objects and storing them.
    
    Clarification: Prevents duplicate detected-object records when executed
    multiple times by checking existing objects for each frame before inserting.
    """
    all_stored_frames = get_frames()
    all_inserted_objects = []
    
    for frame in all_stored_frames:
        frame_id = frame["frame_id"]
        description = frame["description"]
        
        # Extract objects from text description
        extracted_items = extract_objects_from_description(description)
        
        # Check existing objects for this frame to prevent duplicates
        existing_objects = get_objects_for_frame(frame_id)
        existing_types = {obj["object_type"] for obj in existing_objects}
        
        for item in extracted_items:
            obj_type = item["object_type"]
            # Only insert if this object type hasn't already been recorded for this frame
            if obj_type not in existing_types:
                inserted = insert_detected_object(
                    frame_id=frame_id,
                    object_type=obj_type,
                    confidence=item["confidence"],
                    description=item["description"],
                )
                all_inserted_objects.append(inserted)
                existing_types.add(obj_type)  # prevent duplicates within the same run
                
    return all_inserted_objects
