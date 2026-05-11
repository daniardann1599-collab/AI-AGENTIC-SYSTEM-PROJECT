import logging
import sys
from pathlib import Path

# Add src to path
sys.path.append(str(Path(__file__).parent.parent / "src"))

from mac_ai_agent.core.config import AppConfig
from mac_ai_agent.core.logging_config import configure_logging
from mac_ai_agent.agent.action_planner import ActionPlanner
from mac_ai_agent.llm.ollama_client import OllamaClient

def test_action_planner():
    config = AppConfig.from_env()
    configure_logging(config)
    
    llm = OllamaClient(config)
    planner = ActionPlanner(llm)
    
    test_cases = [
        {"goal": "search Tesla stock", "intent": "browser", "payload": "search Tesla stock"},
        {"goal": "open Safari and go to google.com", "intent": "browser", "payload": "open Safari and go to google.com"},
        {"goal": "take a screenshot and analyze it", "intent": "screen_analysis", "payload": "take a screenshot and analyze it"}
    ]
    
    print("\n--- Testing Action Planner ---")
    
    for case in test_cases:
        print(f"\nGoal: '{case['goal']}'")
        plan = planner.create_plan(case['goal'], case['intent'], case['payload'])
        print(f"Goal: {plan.goal}")
        print(f"Confidence: {plan.confidence}")
        for i, step in enumerate(plan.steps, 1):
            print(f"  Step {i}: Tool='{step.tool}', Args={step.args}")

    print("\n--- Test Complete ---")

if __name__ == "__main__":
    test_action_planner()
