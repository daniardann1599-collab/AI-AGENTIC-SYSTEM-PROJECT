import logging
from pathlib import Path

try:
    import cv2
except Exception as exc:
    cv2 = None
    CV2_IMPORT_ERROR = exc
else:
    CV2_IMPORT_ERROR = None

try:
    import numpy as np
except Exception:
    np = None

from mac_ai_agent.vision.models import (
    ChartSummary,
    ImageRegion,
    OCRResult,
    ScreenAnalysis,
    ScreenshotCapture,
    UIElement,
)
from mac_ai_agent.vision.ocr import OCREngine
from mac_ai_agent.vision.preprocessing import ImagePreprocessor
from mac_ai_agent.vision.screenshot import ScreenshotManager


logger = logging.getLogger(__name__)


class ScreenAnalyzer:
    def __init__(
        self,
        screenshot_manager: ScreenshotManager,
        ocr_engine: OCREngine,
        preprocessor: ImagePreprocessor | None = None,
    ) -> None:
        self.screenshot_manager = screenshot_manager
        self.ocr_engine = ocr_engine
        self.preprocessor = preprocessor or ImagePreprocessor()

    def analyze_screen(self, active_window: bool = False) -> ScreenAnalysis:
        screenshot = (
            self.screenshot_manager.capture_active_window()
            if active_window
            else self.screenshot_manager.capture_full_screen()
        )
        return self.analyze_image(screenshot)

    def analyze_image(self, screenshot: ScreenshotCapture) -> ScreenAnalysis:
        logger.info(
            "vision.screen.analyze",
            extra={"path": str(screenshot.path), "source": screenshot.source},
        )
        ocr = self.ocr_engine.extract_text(screenshot.path)
        elements = self.detect_ui_elements(screenshot.path, ocr)
        chart_summary = self.parse_chart_regions(screenshot.path)
        summary = self.summarize_analysis(screenshot, ocr, elements, chart_summary)
        return ScreenAnalysis(
            screenshot=screenshot,
            ocr=ocr,
            ui_elements=elements,
            chart_summary=chart_summary,
            summary=summary,
        )

    def extract_visible_text(self, active_window: bool = False) -> OCRResult:
        screenshot = (
            self.screenshot_manager.capture_active_window()
            if active_window
            else self.screenshot_manager.capture_full_screen()
        )
        return self.ocr_engine.extract_text(screenshot.path)

    def extract_region_text(self, region: ImageRegion, active_window: bool = False) -> OCRResult:
        screenshot = (
            self.screenshot_manager.capture_active_window()
            if active_window
            else self.screenshot_manager.capture_full_screen()
        )
        region_dir = self.screenshot_manager.region_dir
        return self.ocr_engine.extract_region_text(screenshot.path, region, region_dir)

    def detect_ui_elements(self, image_path: Path, ocr: OCRResult | None = None) -> list[UIElement]:
        if cv2 is None:
            logger.warning("vision.ui_detection.degraded", extra={"error": str(CV2_IMPORT_ERROR)})
            return []
        image = self.preprocessor.read_bgr(image_path)
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)
        edges = cv2.Canny(blurred, 50, 150)
        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        image_height, image_width = gray.shape[:2]
        min_area = max(250, int(image_width * image_height * 0.00015))
        max_area = int(image_width * image_height * 0.6)

        elements: list[UIElement] = []
        for contour in contours:
            x, y, width, height = cv2.boundingRect(contour)
            area = width * height
            if area < min_area or area > max_area:
                continue
            if width < 12 or height < 8:
                continue

            region = ImageRegion(x=x, y=y, width=width, height=height)
            kind = self._classify_ui_element(region, image_width, image_height)
            label = self._label_for_region(region, ocr) if ocr else ""
            elements.append(UIElement(kind=kind, region=region, confidence=0.55, label=label))

        elements.sort(key=lambda item: (item.region.y, item.region.x))
        return self._dedupe_elements(elements)[:80]

    def parse_chart_regions(self, image_path: Path) -> ChartSummary:
        if cv2 is None or np is None:
            return ChartSummary(
                found=False,
                region_count=0,
                notes=["Chart parsing unavailable because OpenCV or NumPy could not load."],
            )
        image = self.preprocessor.read_bgr(image_path)
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        edges = cv2.Canny(gray, 60, 180)

        lines = cv2.HoughLinesP(
            edges,
            rho=1,
            theta=np.pi / 180,
            threshold=90,
            minLineLength=80,
            maxLineGap=8,
        )
        if lines is None:
            return ChartSummary(found=False, region_count=0, notes=["No strong chart-like line structure found."])

        horizontal = 0
        vertical = 0
        angled = 0
        for line in lines[:, 0]:
            x1, y1, x2, y2 = line
            dx = abs(x2 - x1)
            dy = abs(y2 - y1)
            if dy <= 4 and dx > 60:
                horizontal += 1
            elif dx <= 4 and dy > 60:
                vertical += 1
            elif dx > 30 and dy > 10:
                angled += 1

        found = horizontal >= 2 and vertical >= 1 and (angled >= 1 or horizontal >= 4)
        notes = [
            f"Detected {horizontal} horizontal line candidates.",
            f"Detected {vertical} vertical line candidates.",
            f"Detected {angled} angled line candidates.",
        ]
        if found:
            notes.append("The screenshot contains chart-like axes or plotted line structure.")
        else:
            notes.append("Line structure is not strong enough to confidently mark a chart.")
        return ChartSummary(found=found, region_count=1 if found else 0, notes=notes)

    def summarize_analysis(
        self,
        screenshot: ScreenshotCapture,
        ocr: OCRResult,
        elements: list[UIElement],
        chart_summary: ChartSummary,
    ) -> str:
        text_preview = self._preview_text(ocr.text)
        element_counts = self._element_counts(elements)
        chart_line = "Chart-like content detected." if chart_summary.found else "No obvious chart detected."
        lines = [
            f"Analyzed {screenshot.source} screenshot: {screenshot.path}",
            f"OCR detected {len(ocr.boxes)} text boxes with average confidence {ocr.average_confidence:.2f}.",
            f"Visible text preview: {text_preview or 'No readable text detected.'}",
            f"UI elements: {element_counts or 'none detected'}.",
            chart_line,
        ]
        return "\n".join(lines)

    @staticmethod
    def _classify_ui_element(region: ImageRegion, image_width: int, image_height: int) -> str:
        aspect_ratio = region.width / max(region.height, 1)
        relative_area = region.area / max(image_width * image_height, 1)
        if relative_area > 0.08:
            return "panel"
        if 1.8 <= aspect_ratio <= 8 and 18 <= region.height <= 80:
            return "button_or_input"
        if region.width > image_width * 0.45 and region.height < 80:
            return "toolbar_or_row"
        if 0.6 <= aspect_ratio <= 1.8 and 16 <= region.width <= 160:
            return "icon_or_control"
        return "ui_region"

    @staticmethod
    def _label_for_region(region: ImageRegion, ocr: OCRResult) -> str:
        labels = []
        for box in ocr.boxes:
            center_x = box.region.x + box.region.width / 2
            center_y = box.region.y + box.region.height / 2
            if region.x <= center_x <= region.x + region.width and region.y <= center_y <= region.y + region.height:
                labels.append(box.text)
        return " ".join(labels[:5])

    @staticmethod
    def _dedupe_elements(elements: list[UIElement]) -> list[UIElement]:
        deduped: list[UIElement] = []
        for element in elements:
            if any(ScreenAnalyzer._regions_overlap(element.region, existing.region) > 0.85 for existing in deduped):
                continue
            deduped.append(element)
        return deduped

    @staticmethod
    def _regions_overlap(first: ImageRegion, second: ImageRegion) -> float:
        x_left = max(first.x, second.x)
        y_top = max(first.y, second.y)
        x_right = min(first.x + first.width, second.x + second.width)
        y_bottom = min(first.y + first.height, second.y + second.height)
        if x_right <= x_left or y_bottom <= y_top:
            return 0.0
        intersection = (x_right - x_left) * (y_bottom - y_top)
        smaller_area = max(1, min(first.area, second.area))
        return intersection / smaller_area

    @staticmethod
    def _preview_text(text: str, limit: int = 240) -> str:
        compact = " ".join(text.split())
        if len(compact) <= limit:
            return compact
        return compact[: limit - 3] + "..."

    @staticmethod
    def _element_counts(elements: list[UIElement]) -> str:
        counts: dict[str, int] = {}
        for element in elements:
            counts[element.kind] = counts.get(element.kind, 0) + 1
        return ", ".join(f"{kind}={count}" for kind, count in sorted(counts.items()))
