from dataclasses import dataclass
from pathlib import Path
import os

try:
    from dotenv import load_dotenv
except Exception:
    load_dotenv = None

from mac_ai_agent.utils.paths import project_root


@dataclass(frozen=True)
class AppConfig:
    app_name: str
    app_env: str
    log_level: str
    data_dir: Path
    log_dir: Path
    database_path: Path
    screenshot_dir: Path
    ollama_host: str
    ollama_model: str
    tesseract_cmd: str | None
    playwright_headless: bool
    max_react_iterations: int
    max_tasks_per_request: int

    @classmethod
    def from_env(cls) -> "AppConfig":
        if load_dotenv is not None:
            load_dotenv()
        root = project_root()

        data_dir = _path_from_env("DATA_DIR", root / "data")
        log_dir = _path_from_env("LOG_DIR", root / "logs")
        database_path = _path_from_env("DATABASE_PATH", data_dir / "agent.sqlite3")
        screenshot_dir = _path_from_env("SCREENSHOT_DIR", data_dir / "screenshots")

        data_dir.mkdir(parents=True, exist_ok=True)
        log_dir.mkdir(parents=True, exist_ok=True)
        screenshot_dir.mkdir(parents=True, exist_ok=True)

        return cls(
            app_name=os.getenv("APP_NAME", "macOS Autonomous AI Agent"),
            app_env=os.getenv("APP_ENV", "development"),
            log_level=os.getenv("LOG_LEVEL", "INFO"),
            data_dir=data_dir,
            log_dir=log_dir,
            database_path=database_path,
            screenshot_dir=screenshot_dir,
            ollama_host=os.getenv("OLLAMA_HOST", "http://localhost:11434"),
            ollama_model=os.getenv("OLLAMA_MODEL", "llama3.2:3b"),
            tesseract_cmd=os.getenv("TESSERACT_CMD") or None,
            playwright_headless=os.getenv("PLAYWRIGHT_HEADLESS", "false").lower() == "true",
            max_react_iterations=int(os.getenv("MAX_REACT_ITERATIONS", "3")),
            max_tasks_per_request=int(os.getenv("MAX_TASKS_PER_REQUEST", "10")),
        )


def _path_from_env(name: str, default: Path) -> Path:
    raw_value = os.getenv(name)
    path = Path(raw_value) if raw_value else default
    return path if path.is_absolute() else project_root() / path
