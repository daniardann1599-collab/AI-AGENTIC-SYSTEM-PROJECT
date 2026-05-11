from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class BrowserResult:
    success: bool
    message: str
    url: str = ""
    title: str = ""
    text: str = ""
    screenshot_path: Path | None = None
    data: dict[str, Any] = field(default_factory=dict)

    def to_agent_data(self) -> dict[str, Any]:
        payload = {
            "url": self.url,
            "title": self.title,
            "text": self.text,
            **self.data,
        }
        if self.screenshot_path:
            payload["path"] = str(self.screenshot_path)
            payload["screenshot"] = str(self.screenshot_path)
        return payload
