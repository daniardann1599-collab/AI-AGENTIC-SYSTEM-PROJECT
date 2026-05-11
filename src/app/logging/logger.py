import logging
import sys
from pathlib import Path

def setup_logger(name: str = "ai_agent", level: int = logging.INFO) -> logging.Logger:
    """Create and configure a logger.

    Logs are written to ``logs/<name>.log`` (relative to project root) and also
    echoed to ``stdout``. The function is idempotent – calling it multiple times
    returns the same logger instance.
    """
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger
    logger.setLevel(level)
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    # Console handler
    ch = logging.StreamHandler(sys.stdout)
    ch.setFormatter(formatter)
    logger.addHandler(ch)
    # File handler
    log_dir = Path(__file__).resolve().parents[3] / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    fh = logging.FileHandler(log_dir / f"{name}.log", encoding="utf-8")
    fh.setFormatter(formatter)
    logger.addHandler(fh)
    logger.propagate = False
    return logger
