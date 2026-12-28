"""Hosted LLM API client module using OpenRouter.

Connects to OpenRouter using environment variables from src/config.py.
Handles prompt dispatch, API errors, timeouts, missing keys, and invalid responses.
Never hardcodes API keys.
"""

import logging
import requests
from typing import Optional, Dict, Any

from src.config import AI_API_KEY, AI_BASE_URL, AI_MODEL, AI_PROVIDER

logger = logging.getLogger(__name__)


def call_llm(prompt: str, system_prompt: Optional[str] = None, temperature: float = 0.2) -> str:
    """Call the hosted OpenRouter LLM API with the given prompt.
    
    Handles missing API keys, connection timeouts, and HTTP errors safely,
    raising clear exceptions rather than fabricating AI results.
    """
    if not AI_API_KEY or AI_API_KEY == "your-openrouter-api-key-here" or AI_API_KEY.strip() == "":
        raise ValueError("AI_API_KEY is not configured. Please set a valid API key in your .env file.")

    headers = {
        "Authorization": f"Bearer {AI_API_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://github.com/flytbase/drone-security-agent",
        "X-Title": "FlytBase Drone Security Analyst",
    }

    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})

    payload = {
        "model": AI_MODEL or "openai/gpt-4o-mini",
        "messages": messages,
        "temperature": temperature,
    }

    url = f"{AI_BASE_URL.rstrip('/')}/chat/completions"

    try:
        response = requests.post(url, json=payload, headers=headers, timeout=30)
        
        if response.status_code != 200:
            raise RuntimeError(
                f"OpenRouter API returned status code {response.status_code}: {response.text}"
            )

        data = response.json()
        choices = data.get("choices", [])
        if not choices:
            raise ValueError(f"Invalid response structure from OpenRouter API: {data}")

        message = choices[0].get("message", {})
        content = message.get("content", "").strip()
        if not content:
            raise ValueError("OpenRouter API returned an empty completion content.")

        return content

    except requests.exceptions.Timeout as e:
        logger.error(f"OpenRouter API request timed out: {e}")
        raise TimeoutError("The AI model request timed out. Please try again later.") from e
    except requests.exceptions.RequestException as e:
        logger.error(f"OpenRouter API network request failed: {e}")
        raise ConnectionError(f"Failed to connect to the AI provider: {e}") from e
    except Exception as e:
        logger.error(f"Unexpected error while calling OpenRouter API: {e}")
        raise
