import logging
from typing import Dict, Any, List, Optional
from dataclasses import dataclass

from mac_ai_agent.llm.ollama_client import OllamaClient
from mac_ai_agent.core.events import AgentCommand, AgentResult

logger = logging.getLogger(__name__)

@dataclass
class RecoveryAction:
    should_retry: bool
    should_ask_clarification: bool
    alternative_tool: Optional[str] = None
    reasoning: str = ""
    clarification_question: Optional[str] = None

class RecoveryManager:
    """
    Handles failures by determining if a retry, clarification, or fallback is needed.
    """

    def __init__(self, llm_client: OllamaClient) -> None:
        self.llm = llm_client
        self.retry_limit = 2
        self.attempt_counts: Dict[str, int] = {}

    def handle_failure(self, goal: str, failed_command: AgentCommand, observation: str) -> RecoveryAction:
        """
        Analyzes a failure and provides a recovery strategy.
        """
        cmd_id = failed_command.command_id
        self.attempt_counts[cmd_id] = self.attempt_counts.get(cmd_id, 0) + 1
        
        if self.attempt_counts[cmd_id] > self.retry_limit:
            logger.warning("recovery.retry_limit_exceeded", extra={"command_id": cmd_id})
            return RecoveryAction(
                should_retry=False,
                should_ask_clarification=True,
                clarification_question=f"I've tried {failed_command.intent} multiple times but it's not working. Could you provide more details or try a different approach?"
            )

        prompt = f"""
        You are the Recovery Manager for a macOS AI agent.
        Goal: {goal}
        Failed Tool: {failed_command.intent}
        Arguments: {failed_command.args}
        Observation of Failure: {observation}
        
        Task: Determine the best way to recover.
        Options:
        - RETRY: The failure looks transient (e.g., page didn't load yet, button missed).
        - CLARIFY: The goal or environment is ambiguous.
        - FALLBACK: Try a different tool (e.g., if 'desktop' failed to open an app, try 'browser' to find information).
        
        Rules:
        1. If you suggest FALLBACK, specify which tool to use instead.
        2. If you suggest CLARIFY, provide the specific question for the user.
        
        Output ONLY a JSON object:
        {{
          "strategy": "RETRY" | "CLARIFY" | "FALLBACK",
          "reasoning": "...",
          "alternative_tool": "...",
          "clarification_question": "..."
        }}
        """
        
        try:
            response_text = self.llm.generate(prompt=prompt, options={"temperature": 0.0})
            import json
            import re
            
            match = re.search(r"\{.*\}", response_text, re.DOTALL)
            if not match:
                raise ValueError("No JSON found in recovery response")
                
            data = json.loads(match.group(0))
            strategy = data.get("strategy", "CLARIFY").upper()
            
            logger.info("recovery.strategy_selected", extra={"strategy": strategy, "command_id": cmd_id})
            
            return RecoveryAction(
                should_retry=(strategy == "RETRY"),
                should_ask_clarification=(strategy == "CLARIFY"),
                alternative_tool=data.get("alternative_tool"),
                reasoning=data.get("reasoning", ""),
                clarification_question=data.get("clarification_question")
            )
            
        except Exception as e:
            logger.error("recovery.error", extra={"error": str(e)})
            return RecoveryAction(False, True, clarification_question="An unexpected error occurred during execution. How should I proceed?")

    def reset_attempts(self, command_id: str):
        if command_id in self.attempt_counts:
            del self.attempt_counts[command_id]
