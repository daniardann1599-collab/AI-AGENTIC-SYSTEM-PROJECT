import json
import logging
import re
from typing import Dict, Any, Optional

from mac_ai_agent.llm.ollama_client import OllamaClient
from mac_ai_agent.core.events import AgentCommand

logger = logging.getLogger(__name__)

class IntentInterpreter:
    """
    Uses LLM to interpret natural language user requests into structured intents.
    """

    def __init__(self, llm_client: OllamaClient) -> None:
        self.llm = llm_client
        self.confidence_threshold = 0.6
        
        # Define available tools for the LLM to choose from
        self.tools_description = """
        Available Intents:
        - screenshot: Capture the desktop or active window.
        - ocr: Read text from a specific image file.
        - extract_text: Extract all text from the screen or a region.
        - screen_analysis: Detailed summary of UI elements and charts.
        - screen_summary: Concise summary of what's on the screen.
        - browser: Open URLs, search the web, or extract page data.
        - finance: Analyze financial CSVs, charts, or dashboards.
        - metatrader: Analyze MetaTrader 5 exported CSVs.
        - remember: Save a note or fact to long-term memory.
        - memory: Retrieve recent conversation or saved facts.
        - workflow: Run a predefined sequence of actions by name.
        - desktop: Natural language desktop automation (open app, type, click).
        - help: Show help information or tool list.
        - chat: General conversation, greetings, or questions not needing tools.
        """

    def interpret(self, raw_text: str) -> Optional[Dict[str, Any]]:
        """
        Interprets the raw text and returns a structured dict with intent and payload.
        """
        prompt = self._build_prompt(raw_text)
        
        try:
            logger.info("intent_interpreter.request", extra={"raw_text": raw_text})
            
            # Use generate with system prompt for better control
            response_text = self.llm.generate(
                prompt=f"User Request: {raw_text}",
                system=prompt,
                options={"temperature": 0.1} # Low temperature for consistent JSON
            )
            
            # Clean response (remove markdown code blocks if present)
            json_str = self._extract_json(response_text)
            if not json_str:
                logger.warning("intent_interpreter.no_json_found", extra={"response": response_text})
                return None
                
            result = json.loads(json_str)
            
            intent = result.get("intent", "unknown")
            confidence = result.get("confidence", 0.0)
            payload_raw = result.get("payload")
            
            # Safe normalization pattern
            if isinstance(payload_raw, (dict, list)):
                payload = json.dumps(payload_raw)
            elif payload_raw is None:
                payload = ""
            else:
                payload = str(payload_raw)
            
            payload = payload.strip()
            
            logger.info(
                "intent_interpreter.result", 
                extra={
                    "intent": intent, 
                    "confidence": confidence,
                    "payload": payload
                }
            )
            
            if confidence < self.confidence_threshold:
                logger.info("intent_interpreter.low_confidence", extra={"confidence": confidence})
                return None
                
            return result
            
        except Exception as e:
            logger.error("intent_interpreter.error", extra={"error": str(e)})
            return None

    def _build_prompt(self, raw_text: str) -> str:
        return f"""
        You are the Intent Interpreter for a macOS AI agent. 
        Your job is to map messy user requests to specific structured tool intents.
        
        {self.tools_description}
        
        Rules:
        1. If the user wants to open an app or perform mouse/keyboard actions, use 'desktop'.
        2. If the user mentions a URL, searching, asks for weather, or asks for information they likely don't have, use 'browser'. Always prefer searching if the answer requires real-time or external data.
        3. If the user mentions stock, market, or CSV data, use 'finance' or 'metatrader'.
        4. Use 'chat' ONLY for simple greetings, clarifications, or requests that don't require external information or desktop action. NEVER use 'chat' for weather.
        5. For payload, provide the normalized parameters needed for the tool.
        
        Output ONLY a JSON object with this schema:
        {{
          "intent": "string",
          "payload": "string",
          "confidence": float (0.0 to 1.0),
          "reasoning": "short explanation"
        }}
        """

    def _extract_json(self, text: str) -> Optional[str]:
        # Try to find JSON block
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if match:
            return match.group(0)
        return None
