"""Tests for AI client and Phase 2 AI analysis, summarization, and historical Q&A functionality using mocked API responses."""

import sys
from pathlib import Path

# Ensure project root is on sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest
import requests

from src.ai_client import call_llm
from src.ai_analysis import generate_session_summary, answer_historical_question
from src.simulator import seed_simulated_session
from src.frame_processor import process_frames
from src.alert_engine import process_security_rules
from src.storage import init_db


@pytest.fixture
def mock_ai_db(tmp_path, monkeypatch):
    """Create an independent temporary database fixture for AI tests."""
    db_path = tmp_path / "ai_test.db"
    monkeypatch.setattr("src.storage.DB_PATH", db_path)
    init_db()
    seed_simulated_session()
    process_frames()
    process_security_rules()
    return db_path


def test_call_llm_success(monkeypatch):
    """Test successful API call to OpenRouter with mocked response."""
    monkeypatch.setattr("src.ai_client.AI_API_KEY", "sk-mock-valid-key")

    class MockResponse:
        status_code = 200
        def json(self):
            return {
                "choices": [
                    {"message": {"content": "Mocked LLM executive surveillance summary."}}
                ]
            }

    monkeypatch.setattr(requests, "post", lambda url, json, headers, timeout: MockResponse())

    result = call_llm(prompt="Summarize session")
    assert result == "Mocked LLM executive surveillance summary."


def test_call_llm_missing_key(monkeypatch):
    """Test that missing or placeholder API key raises ValueError."""
    monkeypatch.setattr("src.ai_client.AI_API_KEY", "your-openrouter-api-key-here")
    with pytest.raises(ValueError, match="AI_API_KEY is not configured"):
        call_llm(prompt="Test")


def test_call_llm_api_error(monkeypatch):
    """Test handling of non-200 API status code."""
    monkeypatch.setattr("src.ai_client.AI_API_KEY", "sk-mock-valid-key")

    class MockErrorResponse:
        status_code = 401
        text = "Unauthorized API Key"

    monkeypatch.setattr(requests, "post", lambda url, json, headers, timeout: MockErrorResponse())

    with pytest.raises(RuntimeError, match="OpenRouter API returned status code 401"):
        call_llm(prompt="Test")


def test_generate_session_summary(mock_ai_db, monkeypatch):
    """Test AI session summary generation with mocked LLM."""
    monkeypatch.setattr("src.ai_client.AI_API_KEY", "sk-mock-valid-key")

    class MockResponse:
        status_code = 200
        def json(self):
            return {
                "choices": [
                    {"message": {"content": "Monitoring session active. 4 frames processed with 3 security alerts logged."}}
                ]
            }

    monkeypatch.setattr(requests, "post", lambda url, json, headers, timeout: MockResponse())

    summary = generate_session_summary()
    assert "4 frames processed" in summary or "Monitoring session active" in summary


def test_answer_historical_question_grounded(mock_ai_db, monkeypatch):
    """Test grounded historical Q&A with mocked LLM retrieval response."""
    monkeypatch.setattr("src.ai_client.AI_API_KEY", "sk-mock-valid-key")

    class MockResponse:
        status_code = 200
        def json(self):
            return {
                "choices": [
                    {"message": {"content": "Yes, a person was detected near the main entrance gate in Frame #2."}}
                ]
            }

    monkeypatch.setattr(requests, "post", lambda url, json, headers, timeout: MockResponse())

    answer = answer_historical_question("Was a person detected near the gate?")
    assert "person" in answer.lower() or "entrance" in answer.lower()


def test_answer_historical_question_no_match(mock_ai_db, monkeypatch):
    """Test grounded historical Q&A when question asks about non-existent records."""
    monkeypatch.setattr("src.ai_client.AI_API_KEY", "sk-mock-valid-key")

    class MockResponse:
        status_code = 200
        def json(self):
            return {
                "choices": [
                    {"message": {"content": "No matching records found in the database."}}
                ]
            }

    monkeypatch.setattr(requests, "post", lambda url, json, headers, timeout: MockResponse())

    answer = answer_historical_question("Was a helicopter spotted landing on the roof?")
    assert "no matching records" in answer.lower()
from src.ai_analysis import analyze_frame_with_ai


def test_analyze_frame_with_ai_success(monkeypatch):
    """Test successful AI frame analysis with mocked LLM response."""
    monkeypatch.setattr("src.ai_client.AI_API_KEY", "sk-mock-valid-key")

    class MockResponse:
        status_code = 200
        def json(self):
            return {
                "choices": [
                    {
                        "message": {
                            "content": '{"objects_detected": ["person"], "activity": "Person near entrance", "security_relevance": "Potential unauthorized entry", "risk_level": "medium"}'
                        }
                    }
                ]
            }

    monkeypatch.setattr(requests, "post", lambda url, json, headers, timeout: MockResponse())

    analysis = analyze_frame_with_ai("Drone patrol: A person detected near the main entrance gate.")
    assert analysis["ai_analyzed"] is True
    assert "person" in analysis["objects_detected"]
    assert analysis["risk_level"] == "medium"


def test_analyze_frame_with_ai_malformed_response(monkeypatch):
    """Test handling of malformed or invalid JSON response from AI."""
    monkeypatch.setattr("src.ai_client.AI_API_KEY", "sk-mock-valid-key")

    class MockResponse:
        status_code = 200
        def json(self):
            return {
                "choices": [
                    {"message": {"content": "Not valid JSON response"}}
                ]
            }

    monkeypatch.setattr(requests, "post", lambda url, json, headers, timeout: MockResponse())

    with pytest.raises(Exception):
        analyze_frame_with_ai("Test frame")


def test_analyze_frame_with_ai_api_failure(monkeypatch):
    """Test handling of API failure during frame analysis."""
    monkeypatch.setattr("src.ai_client.AI_API_KEY", "sk-mock-valid-key")

    class MockErrorResponse:
        status_code = 500
        text = "Internal Server Error"

    monkeypatch.setattr(requests, "post", lambda url, json, headers, timeout: MockErrorResponse())

    with pytest.raises(Exception):
        analyze_frame_with_ai("Test frame")

