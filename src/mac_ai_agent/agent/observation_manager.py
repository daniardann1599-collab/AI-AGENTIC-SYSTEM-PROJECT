import logging
from dataclasses import dataclass, field
from typing import Dict, Any, Optional

from mac_ai_agent.vision.vision_manager import VisionManager

logger = logging.getLogger(__name__)

@dataclass
class ScreenObservation:
    success: bool
    summary: str
    text_content: str = ""
    elements_count: int = 0
    raw_data: Dict[str, Any] = field(default_factory=dict)

class ObservationManager:
    """
    Captures and summarizes the visible screen state to provide feedback to the LLM.
    """

    def __init__(self, vision_manager: VisionManager) -> None:
        self.vision = vision_manager

    def capture_screen_state(self) -> ScreenObservation:
        """
        Captures the current screen state using OCR and UI analysis.
        """
        logger.info("observation.capture_start")
        try:
            # We use the existing screen_summary tool capability
            result = self.vision.summarize_screen()
            
            if not result.success:
                return ScreenObservation(False, f"Failed to capture screen: {result.message}")
            
            summary = result.message
            text_content = result.data.get("text", "")
            elements = result.data.get("elements", [])
            
            return ScreenObservation(
                success=True,
                summary=summary,
                text_content=text_content,
                elements_count=len(elements),
                raw_data=result.data
            )
        except Exception as e:
            logger.error("observation.capture_error", extra={"error": str(e)})
            return ScreenObservation(False, f"Observation error: {str(e)}")

    def format_for_llm(self, observation: ScreenObservation) -> str:
        """
        Formats the observation into a concise string for the LLM.
        """
        if not observation.success:
            return f"Observation Failed: {observation.summary}"
            
        return f"""
Visible Screen State:
- Summary: {observation.summary}
- UI Elements detected: {observation.elements_count}
- Key Text: {observation.text_content[:200]}...
"""
