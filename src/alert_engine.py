"""Alert engine module.

Coordinates fetching frames and objects, evaluating security rules,
checking for existing records to prevent duplicates (per frame),
and persisting events and alerts into SQLite.
"""

from typing import Any, Dict, List

from src.security_rules import evaluate_frame_rules
from src.storage import (
    get_alerts,
    get_events,
    get_frames,
    get_objects_for_frame,
    insert_alert,
    insert_event,
)


def process_security_rules() -> List[Dict[str, Any]]:
    """Process all stored frames and objects through the security rules engine.
    
    Persists new events and alerts, ensuring no duplicate events/alerts are created
    for the same frame when executed repeatedly.
    """
    frames = get_frames()
    created_alerts = []
    
    # Fetch existing events and alerts to support deduplication
    existing_events = get_events()
    existing_alerts = get_alerts()
    
    existing_event_descs = {e["description"] for e in existing_events}
    existing_alert_msgs = {a["message"] for a in existing_alerts}
    
    for frame in frames:
        frame_id = frame["frame_id"]
        detected_objs = get_objects_for_frame(frame_id)
        
        matches = evaluate_frame_rules(frame, detected_objs)
        
        for match in matches:
            event_desc = match["event_description"]
            alert_msg = match["alert_message"]
            
            # Deduplication: Check if an event/alert for this specific frame description context already exists
            if event_desc in existing_event_descs and alert_msg in existing_alert_msgs:
                continue  # Skip duplicate
                
            # 1. Insert Event
            event = insert_event(
                timestamp=frame["timestamp"],
                description=event_desc,
                severity=match["severity"],
                status="open",
            )
            existing_event_descs.add(event_desc)
            
            # 2. Insert Alert linked to event
            alert = insert_alert(
                event_id=event["event_id"],
                timestamp=frame["timestamp"],
                alert_type=match["alert_type"],
                message=alert_msg,
                resolved=False,
            )
            existing_alert_msgs.add(alert_msg)
            
            created_alerts.append({
                "event": event,
                "alert": alert,
            })
            
    return created_alerts
