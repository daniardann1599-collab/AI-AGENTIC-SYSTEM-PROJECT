import logging
import sys
from pathlib import Path

# Add src to path
sys.path.append(str(Path(__file__).parent.parent / "src"))

from mac_ai_agent.core.config import AppConfig
from mac_ai_agent.core.logging_config import configure_logging
from mac_ai_agent.agent.command_parser import CommandParser
from mac_ai_agent.agent.intent_interpreter import IntentInterpreter
from mac_ai_agent.llm.ollama_client import OllamaClient

def test_ai_interpretation():
    config = AppConfig.from_env()
    configure_logging(config)
    
    llm = OllamaClient(config)
    interpreter = IntentInterpreter(llm)
    parser = CommandParser(interpreter)
    
    test_cases = [
        "opn safri",
        "serch for apple stock",
        "take a screnshot",
        "chek tesla stok",
        "what is on my screen right now?",
        "hello there",
        "/screenshot" 
    ]
    
    print("\n--- Testing AI-Assisted Interpretation ---")
    
    for text in test_cases:
        print(f"\nUser Input: '{text}'")
        commands = parser.parse_many(text)
        for cmd in commands:
            print(f"Result -> Intent: '{cmd.intent}', Payload: '{cmd.payload}'")

    print("\n--- Test Complete ---")

if __name__ == "__main__":
    test_ai_interpretation()
