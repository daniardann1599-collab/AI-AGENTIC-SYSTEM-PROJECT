import json
import logging
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional

from mac_ai_agent.llm.ollama_client import OllamaClient

logger = logging.getLogger(__name__)

@dataclass
class ActionStep:
    tool: str
    args: Dict[str, Any] = field(default_factory=dict)

@dataclass
class ExecutionPlan:
    goal: str
    reasoning: str = ""
    steps: List[ActionStep] = field(default_factory=list)
    confidence: float = 1.0

class ActionPlanner:
    """
    Converts high-level intents and payloads into structured execution plans.
    """

    def __init__(self, llm_client: OllamaClient) -> None:
        self.llm = llm_client
        self.available_tools = [
            "screenshot", "ocr", "extract_text", "screen_analysis", 
            "screen_summary", "browser", "finance", "metatrader", 
            "workflow", "desktop", "help", "chat"
        ]

    def create_plan(self, goal: str, intent: str, payload: str) -> ExecutionPlan:
        """
        Generates a structured plan for the given goal, intent, and payload.
        """
        logger.info("action_planner.create_plan", extra={"goal": goal, "intent": intent})
        
        # For simple intents, we might not need a complex plan (1 step)
        # But for complex ones like "browser", we might want to decompose.
        
        prompt = self._build_planner_prompt(goal, intent, payload)
        
        try:
            response_text = self.llm.generate(
                prompt=f"Goal: {goal}\nIntent: {intent}\nPayload: {payload}",
                system=prompt,
                options={"temperature": 0.0}
            )
            
            json_str = self._extract_json(response_text)
            if not json_str:
                return self._fallback_plan(goal, intent, payload)
                
            data = json.loads(json_str)
            
            steps = []
            for step_data in data.get("steps", []):
                tool = step_data.get("tool")
                if tool in self.available_tools:
                    steps.append(ActionStep(
                        tool=tool,
                        args=step_data.get("args", {})
                    ))
                else:
                    logger.warning("action_planner.invalid_tool", extra={"tool": tool})
            
            plan = ExecutionPlan(
                goal=data.get("goal", goal),
                reasoning=data.get("reasoning", ""),
                steps=steps,
                confidence=data.get("confidence", 1.0)
            )
            
            logger.info("action_planner.plan_generated", extra={"steps_count": len(steps)})
            return plan
            
        except Exception as e:
            logger.error("action_planner.error", extra={"error": str(e)})
            return self._fallback_plan(goal, intent, payload)

    def _build_planner_prompt(self, goal: str, intent: str, payload: str) -> str:
        tools_info = "\n".join([f"- {tool}" for tool in self.available_tools])
        return f"""
        You are the Action Planner for a macOS AI agent.
        Your goal is to decompose a user request into a sequence of structured tool calls.
        
        Available Tools:
        {tools_info}
        
        Rules:
        1. Output ONLY a JSON object.
        2. 'goal' should be a concise summary of the task.
        3. 'reasoning' should be a short explanation of your plan.
        4. 'steps' is a list of objects with 'tool' and 'args'.
        5. 'args' must be a dictionary of parameters for that tool.
        6. For 'desktop', use action 'search_google' with 'query' for all internet searches (this uses Safari).
        7. Only use 'browser' tool if you need to extract specific content from a known URL.
        8. If the request requires information or data that isn't provided, ALWAYS include a 'desktop' step with 'search_google' to research it in Safari.
        9. Do NOT hallucinate tools. Use ONLY the available tools listed above.
        
        Example Output:
        {{
          "goal": "Search Tesla stock",
          "reasoning": "I need to research the current stock price using Safari.",
          "steps": [
            {{ "tool": "desktop", "args": {{ "action": "search_google", "query": "Tesla stock price" }} }}
          ],
          "confidence": 0.95
        }}
        
        Example Output 2:
        {{
          "goal": "Open Spotify",
          "reasoning": "I will open the Spotify application.",
          "steps": [
            {{ "tool": "desktop", "args": {{ "action": "open_app", "app_name": "Spotify" }} }}
          ],
          "confidence": 0.99
        }}
        """

    def _fallback_plan(self, goal: str, intent: str, payload: str) -> ExecutionPlan:
        """Simple one-step plan as fallback."""
        return ExecutionPlan(
            goal=goal,
            steps=[ActionStep(tool=intent, args={"payload": payload})]
        )

    def _extract_json(self, text: str) -> Optional[str]:
        import re
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if match:
            return match.group(0)
        return None

    def validate_plan(self, plan: ExecutionPlan) -> bool:
        """Validates that all tools in the plan are known."""
        if not plan.steps:
            return False
        return all(step.tool in self.available_tools for step in plan.steps)
