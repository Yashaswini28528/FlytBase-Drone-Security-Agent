"""Basic configuration for the FlytBase Drone Security Analyst Agent.

Loads environment variables from a .env file (if present) and exposes
simple, environment-driven settings for paths and AI provider config.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# Load variables from .env if present (no error if .env is missing).
load_dotenv()

# Base paths (project root is the parent of the src/ directory).
BASE_DIR = Path(__file__).resolve().parent.parent

# Data directory (creates it if missing).
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

# SQLite database path (database logic will be added in Stage 2+).
DB_PATH = DATA_DIR / "drone_security.db"

# AI Provider Configuration (configurable, independent of Cline).
AI_PROVIDER = os.getenv("AI_PROVIDER", "openrouter")
AI_API_KEY = os.getenv("AI_API_KEY", "")
AI_BASE_URL = os.getenv("AI_BASE_URL", "https://openrouter.ai/api/v1")
AI_MODEL = os.getenv("AI_MODEL", "")

# Application Settings.
APP_NAME = os.getenv("APP_NAME", "FlytBase Drone Security Analyst")
DEBUG = os.getenv("DEBUG", "False").lower() == "true"
