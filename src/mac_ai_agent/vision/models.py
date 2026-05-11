from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class ImageRegion:
    x: int
    y: int
    width: int
    height: int

    @property
    def area(self) -> int:
        return self.width * self.height


@dataclass(frozen=True)
class ScreenshotCapture:
    path: Path
    source: str
    region: ImageRegion | None = None


@dataclass(frozen=True)
class OCRBox:
    text: str
    confidence: float
    region: ImageRegion


@dataclass(frozen=True)
class OCRResult:
    image_path: Path
    text: str
    boxes: list[OCRBox] = field(default_factory=list)
    average_confidence: float = 0.0
    processed_image_path: Path | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "image_path": str(self.image_path),
            "text": self.text,
            "average_confidence": self.average_confidence,
            "processed_image_path": str(self.processed_image_path) if self.processed_image_path else None,
            "boxes": [
                {
                    "text": box.text,
                    "confidence": box.confidence,
                    "region": box.region.__dict__,
                }
                for box in self.boxes
            ],
        }


@dataclass(frozen=True)
class UIElement:
    kind: str
    region: ImageRegion
    confidence: float
    label: str = ""


@dataclass(frozen=True)
class ChartSummary:
    found: bool
    region_count: int
    notes: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class ScreenAnalysis:
    screenshot: ScreenshotCapture
    ocr: OCRResult
    ui_elements: list[UIElement]
    chart_summary: ChartSummary
    summary: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "screenshot": {
                "path": str(self.screenshot.path),
                "source": self.screenshot.source,
                "region": self.screenshot.region.__dict__ if self.screenshot.region else None,
            },
            "ocr": self.ocr.to_dict(),
            "ui_elements": [
                {
                    "kind": element.kind,
                    "region": element.region.__dict__,
                    "confidence": element.confidence,
                    "label": element.label,
                }
                for element in self.ui_elements
            ],
            "chart_summary": {
                "found": self.chart_summary.found,
                "region_count": self.chart_summary.region_count,
                "notes": self.chart_summary.notes,
            },
            "summary": self.summary,
        }
