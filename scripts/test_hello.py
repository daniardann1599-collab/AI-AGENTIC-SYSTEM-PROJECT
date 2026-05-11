import logging
import sys
from pathlib import Path

# Add src to path
sys.path.append(str(Path(__file__).parent.parent / "src"))

from mac_ai_agent.core.config import AppConfig
from mac_ai_agent.core.logging_config import configure_logging
from mac_ai_agent.agent.react_engine import ReactEngine
from mac_ai_agent.agent.command_parser import CommandParser
from mac_ai_agent.memory.memory_manager import MemoryManager

def test_hello_fallback():
    config = AppConfig.from_env()
    configure_logging(config)
    
    from mac_ai_agent.storage.database import SQLiteDatabase
    db = SQLiteDatabase(config.database_path)
    memory = MemoryManager(db)
    engine = ReactEngine(config, memory)
    parser = CommandParser()
    
    print("\n--- Testing 'hello' fallback ---")
    raw_text = "hello"
    commands = parser.parse_many(raw_text)
    
    for cmd in commands:
        print(f"Parsed Command: Intent='{cmd.intent}', Payload='{cmd.payload}'")
        result = engine._act(cmd)
        print(f"Agent Result Success: {result.success}")
        print(f"Agent Message: {result.message}")
        
    print("\n--- Test Complete ---")

if __name__ == "__main__":
    test_hello_fallback()
