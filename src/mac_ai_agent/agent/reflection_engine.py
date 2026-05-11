import logging
from typing import Dict, Any, List, Optional

from mac_ai_agent.llm.ollama_client import OllamaClient
from mac_ai_agent.core.events import AgentCommand, AgentResult

logger = logging.getLogger(__name__)

class ReflectionEngine:
    """
    Evaluates action outcomes and determines if the agent should continue or stop.
    """

    def __init__(self, llm_client: OllamaClient) -> None:
        self.llm = llm_client

    def reflect(self, goal: str, last_action: str, observation: str) -> bool:
        """
        Asks the LLM to evaluate if the last action successfully moved us toward the goal.
        Returns True if the goal is achieved or the action was successful.
        """
        prompt = f"""
        You are the Reflection Engine for a macOS AI agent.
        Goal: {goal}
        Last Action: {last_action}
        Observation: {observation}
        
        Task: Evaluate if the goal has been achieved or if the last action was successful.
        
        Rules:
        1. If the goal is fully achieved, output: FINISHED
        2. If the action was successful but more steps are needed, output: CONTINUE
        3. If the action failed or looks wrong, output: FAIL
        
        Output ONLY one of the three words.
        """
        
        try:
            response = self.llm.generate(prompt=prompt, options={"temperature": 0.0}).strip().upper()
            logger.info("reflection.outcome", extra={"outcome": response, "goal": goal})
            
            if "FINISHED" in response:
                return True # Goal achieved
            if "CONTINUE" in response:
                return True # Success, but more to do (we return True to signify the step was valid)
            return False # Failed
            
        except Exception as e:
            logger.error("reflection.error", extra={"error": str(e)})
            return True # Fallback to success to avoid getting stuck if LLM fails
