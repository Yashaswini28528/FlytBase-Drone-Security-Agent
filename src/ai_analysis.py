"""AI Analysis, Summarization, and Grounded Historical Q&A module.

Leverages src/ai_client.py to:
1. Analyze frame descriptions to extract objects, activities, and security events.
2. Generate an executive AI monitoring session summary from stored SQLite records.
3. Perform historical Q&A using strict retrieval-augmented generation (RAG) grounded in SQLite records.
"""

import json
import logging
from typing import Any, Dict, List

from src.ai_client import call_llm
from src.search import search_frames
from src.storage import get_events, get_alerts, get_frames

logger = logging.getLogger(__name__)


def analyze_frame_with_ai(frame_description: str) -> Dict[str, Any]:
    """Analyze a simulated drone frame description using OpenRouter LLM.
    
    Extracts objects, activities, contextual observations, and security relevance.
    Strictly preserves deterministic rules for alerts; AI never invents alerts.
    """
    system_prompt = (
        "You are an AI drone security analyst. Analyze the provided drone camera frame description "
        "and return a JSON object with the following exact keys:\n"
        "1. \"objects_detected\": list of strings (e.g., [\"person\", \"vehicle\"])\n"
        "2. \"activity\": string describing the activity or observation\n"
        "3. \"security_relevance\": string assessing security context\n"
        "4. \"risk_level\": string (\"low\", \"medium\", or \"high\")\n"
        "Return ONLY valid JSON with no markdown formatting."
    )

    prompt = f"Frame Description: \"{frame_description}\""

    try:
        response_text = call_llm(prompt=prompt, system_prompt=system_prompt, temperature=0.1)
        cleaned = response_text.replace("```json", "").replace("```", "").strip()
        data = json.loads(cleaned)
        return {
            "objects_detected": data.get("objects_detected", []),
            "activity": data.get("activity", frame_description),
            "security_relevance": data.get("security_relevance", ""),
            "risk_level": data.get("risk_level", "low"),
            "ai_analyzed": True,
        }
    except Exception as e:
        logger.error(f"AI frame analysis failed: {e}")
        raise RuntimeError(f"AI frame analysis failed: {e}") from e


def generate_session_summary() -> str:
    """Generate an executive AI monitoring session summary from stored SQLite records."""
    frames = get_frames()
    events = get_events()
    alerts = get_alerts()

    if not frames:
        return "No surveillance session data available to summarize."

    summary_context = (
        f"Total Frames Processed: {len(frames)}\n"
        f"Total Events Logged: {len(events)}\n"
        f"Total Security Alerts: {len(alerts)}\n\n"
        "Recent Events & Alerts:\n"
    )
    for e in events[-5:]:
        summary_context += f"- [{e['severity'].upper()}] {e['description']} ({e['timestamp']})\n"

    system_prompt = (
        "You are a senior drone security analyst. Provide a concise, professional executive summary "
        "(1-2 sentences) of the monitoring session based strictly on the provided telemetry and security records."
    )

    try:
        return call_llm(prompt=summary_context, system_prompt=system_prompt, temperature=0.2)
    except Exception as e:
        logger.warning(f"AI session summary generation failed: {e}")
        return f"Monitoring session completed with {len(frames)} frames analyzed and {len(alerts)} security alerts recorded."


def answer_historical_question(question: str) -> str:
    """Answer historical questions using strict retrieval-augmented generation (RAG).
    
    1. Searches SQLite records using search_frames() or event lookups.
    2. Constructs a strict context prompt from retrieved records.
    3. Prompts LLM to answer ONLY from retrieved records. If none match, states so.
    """
    q_lower = question.lower()
    obj_query = None
    if "person" in q_lower or "people" in q_lower or "gate" in q_lower or "entrance" in q_lower:
        obj_query = "person"
    elif "vehicle" in q_lower or "car" in q_lower or "loading" in q_lower:
        obj_query = "vehicle"

    retrieved_frames = search_frames(object_type=obj_query)
    events = get_events()
    alerts = get_alerts()

    if not retrieved_frames and not events:
        return "No matching surveillance records found in the database."

    context_str = "SURVEILLANCE RECORDS DATABASE:\n\nFRAMES:\n"
    for f in retrieved_frames[:10]:
        context_str += f"- Frame #{f['frame_number']} ({f['timestamp']}): {f['description']}\n"

    context_str += "\nSECURITY EVENTS:\n"
    for e in events:
        context_str += f"- [{e['severity'].upper()}] {e['description']} at {e['timestamp']}\n"

    context_str += "\nSECURITY ALERTS:\n"
    for a in alerts:
        context_str += f"- [{a['alert_type']}] {a['message']} at {a['timestamp']}\n"

    system_prompt = (
        "You are a strict grounded AI surveillance assistant. Answer the user's question using "
        "ONLY the provided SURVEILLANCE RECORDS DATABASE. Do not assume or invent any information. "
        "If the answer cannot be found in the records, state clearly: 'No matching records found in the database.'"
    )

    prompt = f"User Question: {question}\n\n{context_str}"

    try:
        return call_llm(prompt=prompt, system_prompt=system_prompt, temperature=0.0)
    except Exception as e:
        logger.error(f"AI Historical Q&A failed: {e}")
        return f"Retrieved {len(retrieved_frames)} matching frames and {len(events)} security events from records, but AI analysis is currently offline ({e})."

