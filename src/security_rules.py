"""Security rules definition module.

Contains simple Python rule-based logic to evaluate frames and detected objects
against specific security scenarios:
1. Person near the main entrance gate (Medium severity).
2. Vehicle near the restricted loading area (High severity).
3. Person standing next to a vehicle near the perimeter (High severity).
"""

from typing import Any, Dict, List


def evaluate_frame_rules(frame: Dict[str, Any], detected_objects: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Evaluate security rules for a single frame and its detected objects.
    
    Returns a list of triggered rule matches, each containing event and alert details.
    """
    triggered_rules = []
    description = frame.get("description", "").lower()
    
    # Extract object types present in this frame
    object_types = {obj["object_type"] for obj in detected_objects}
    
    # Rule 1: Person near the main entrance gate -> Medium severity
    if "person" in object_types and ("entrance" in description or "gate" in description):
        # Ensure it's not restricted area or perimeter vehicle
        if "restricted" not in description and "perimeter" not in description:
            triggered_rules.append({
                "alert_type": "unauthorized_person_entrance",
                "severity": "medium",
                "event_description": f"Security Event: Person detected near the main entrance (Frame #{frame.get('frame_number')}): {frame.get('description')}",
                "alert_message": "Person detected near the main entrance gate.",
            })

    # Rule 2: Vehicle near the restricted loading area -> High severity
    if "vehicle" in object_types and ("restricted" in description or "loading area" in description):
        triggered_rules.append({
            "alert_type": "restricted_area_vehicle",
            "severity": "high",
            "event_description": f"Security Event: Vehicle in restricted area (Frame #{frame.get('frame_number')}): {frame.get('description')}",
            "alert_message": "Vehicle parked near the restricted loading area.",
        })

    # Rule 3: Person standing next to a vehicle near the perimeter -> High severity
    # Clarification: Check description for relevant context, do not trigger merely on co-occurrence
    if "person" in object_types and "vehicle" in object_types and "perimeter" in description:
        triggered_rules.append({
            "alert_type": "person_near_vehicle_perimeter",
            "severity": "high",
            "event_description": f"Security Event: Person near vehicle at perimeter (Frame #{frame.get('frame_number')}): {frame.get('description')}",
            "alert_message": "Person standing next to a vehicle near the perimeter.",
        })

    return triggered_rules
