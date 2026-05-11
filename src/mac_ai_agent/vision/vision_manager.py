import logging
from typing import Dict, Any, List

from mac_ai_agent.core.events import AgentResult
from mac_ai_agent.vision.screenshot import ScreenshotManager
from mac_ai_agent.vision.ocr import OCREngine
from mac_ai_agent.vision.screen_analysis import ScreenAnalyzer

logger = logging.getLogger(__name__)

class VisionManager:
    """
    Orchestrates OCR and screen analysis to provide a high-level observation of the screen.
    """

    def __init__(self, screenshot: ScreenshotManager, ocr: OCREngine, analyzer: ScreenAnalyzer) -> None:
        self.screenshot = screenshot
        self.ocr = ocr
        self.analyzer = analyzer

    def summarize_screen(self) -> AgentResult:
        """
        Takes a screenshot and provides a comprehensive summary of what is visible.
        """
        logger.info("vision.summarize_screen.start")
        try:
            # Use the consolidated analyzer which handles capture, ocr, and detection
            analysis = self.analyzer.analyze_screen(active_window=False)
            
            return AgentResult(
                command_id="vision-summary",
                success=True,
                message=analysis.summary,
                data={
                    "text": analysis.ocr.text,
                    "elements": [e.__dict__ for e in analysis.ui_elements],
                    "screenshot_path": str(analysis.screenshot.path),
                    "chart": analysis.chart_summary.__dict__
                }
            )
        except Exception as e:
            logger.error("vision.summarize_screen.error", extra={"error": str(e)})
            return AgentResult("vision", False, f"Vision analysis failed: {str(e)}")
