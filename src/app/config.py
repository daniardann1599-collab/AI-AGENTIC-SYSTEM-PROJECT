# src/app/config.py
"""Application configuration loader.

Loads environment variables from a ``.env`` file using ``python-dotenv`` and
exposes a typed ``Config`` dataclass for easy access throughout the project.
"""

import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

# Load .env from the project root (two levels up from this file)
PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENV_PATH = PROJECT_ROOT / ".env"
if ENV_PATH.exists():
    load_dotenv(dotenv_path=ENV_PATH)

@dataclass(frozen=True)
class Config:
    """Typed configuration holder.
    
    All fields have sensible defaults that can be overridden via the ``.env`` file.
    """
    # Ollama LLM endpoint
    OLLAMA_HOST: str = os.getenv("OLLAMA_HOST", "http://localhost:11434")
    # Path to the Tesseract executable (if not in PATH)
    TESSERACT_CMD: str = os.getenv("TESSERACT_CMD", "tesseract")
    # SQLite database file for short‑term memory
    DB_PATH: Path = Path(os.getenv("DB_PATH", PROJECT_ROOT / "data" / "memory.db"))
    # Logging configuration
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO").upper()
    # Screenshot folder
    SCREENSHOT_DIR: Path = Path(os.getenv("SCREENSHOT_DIR", PROJECT_ROOT / "logs" / "screenshots"))

    def __post_init__(self) -> None:
        # Ensure directories exist
        self.DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        self.SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
