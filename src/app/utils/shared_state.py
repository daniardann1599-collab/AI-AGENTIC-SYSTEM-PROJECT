import threading
from typing import Any, Dict

class SharedState:
    """A simple thread‑safe key/value store.

    The ReAct controller, UI, and automation engines can read/write arbitrary data
    without worrying about race conditions.
    """

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._store: Dict[str, Any] = {}

    def set(self, key: str, value: Any) -> None:
        with self._lock:
            self._store[key] = value

    def get(self, key: str, default: Any = None) -> Any:
        with self._lock:
            return self._store.get(key, default)

    def delete(self, key: str) -> None:
        with self._lock:
            self._store.pop(key, None)

    def snapshot(self) -> Dict[str, Any]:
        """Return a shallow copy of the current state for debugging/logging."""
        with self._lock:
            return dict(self._store)
