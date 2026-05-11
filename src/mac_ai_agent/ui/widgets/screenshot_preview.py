from pathlib import Path
from typing import Any

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import QLabel, QVBoxLayout, QWidget


class ScreenshotPreview(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.current_path: Path | None = None

        self.image_label = QLabel("No screenshot yet")
        self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image_label.setMinimumHeight(180)
        self.image_label.setObjectName("MutedLabel")

        self.path_label = QLabel("")
        self.path_label.setObjectName("MutedLabel")
        self.path_label.setWordWrap(True)

        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        layout.addWidget(self.image_label, stretch=1)
        layout.addWidget(self.path_label)
        self.setLayout(layout)

    def update_from_result_data(self, data: dict[str, Any]) -> None:
        path = self._find_image_path(data)
        if path is None:
            return
        self.set_image(path)

    def set_image(self, path: Path) -> None:
        if not path.exists():
            self.image_label.setText(f"Image not found:\n{path}")
            return

        self.current_path = path
        self.path_label.setText(str(path))
        self._render_pixmap()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._render_pixmap()

    def _render_pixmap(self) -> None:
        if self.current_path is None:
            return
        pixmap = QPixmap(str(self.current_path))
        if pixmap.isNull():
            self.image_label.setText(f"Could not load image:\n{self.current_path}")
            return
        scaled = pixmap.scaled(
            self.image_label.size(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self.image_label.setPixmap(scaled)

    def _find_image_path(self, data: dict[str, Any]) -> Path | None:
        candidates = [
            data.get("path"),
            data.get("image_path"),
            data.get("processed_image_path"),
            data.get("screenshot"),
        ]
        screenshot = data.get("screenshot")
        if isinstance(screenshot, dict):
            candidates.append(screenshot.get("path"))
        ocr = data.get("ocr")
        if isinstance(ocr, dict):
            candidates.extend([ocr.get("image_path"), ocr.get("processed_image_path")])

        for candidate in candidates:
            if candidate:
                path = Path(str(candidate))
                if path.suffix.lower() in {".png", ".jpg", ".jpeg", ".bmp", ".tiff"}:
                    return path
        return None
