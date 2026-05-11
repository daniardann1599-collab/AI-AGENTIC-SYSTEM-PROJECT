import logging
import sys
from pathlib import Path

# Add src to path
sys.path.append(str(Path(__file__).parent.parent / "src"))

from mac_ai_agent.core.config import AppConfig
from mac_ai_agent.core.logging_config import configure_logging
from mac_ai_agent.llm.ollama_client import OllamaClient

def test_ollama_integration():
    # 1. Setup
    config = AppConfig.from_env()
    configure_logging(config)
    logger = logging.getLogger("test_ollama")
    
    logger.info("Starting Ollama integration test...")
    logger.info(f"Configured Model: {config.ollama_model}")
    logger.info(f"Configured Host: {config.ollama_host}")
    
    client = OllamaClient(config)
    
    # 2. Connectivity Test
    print("\n--- Phase 1: Connectivity Check ---")
    if client.check_connection():
        print("✅ Ollama service is reachable.")
    else:
        print("❌ Ollama service is NOT reachable. Is it running?")
        return

    # 3. Model Availability Test
    print("\n--- Phase 2: Model Availability ---")
    if client.verify_model_exists():
        print(f"✅ Model '{config.ollama_model}' is available.")
    else:
        print(f"⚠️ Model '{config.ollama_model}' not found in local library.")
        print(f"Suggested action: Run 'ollama pull {config.ollama_model}' in your terminal.")

    # 4. Simple Generation Test
    print("\n--- Phase 3: Simple Generation ---")
    prompt = "Tell me a very short joke about robots."
    print(f"Prompt: {prompt}")
    
    response = client.generate(prompt)
    
    if "Error:" in response:
        print(f"❌ Generation failed: {response}")
    else:
        print(f"✅ Response received:\n{response}")

    print("\n--- Test Complete ---")

if __name__ == "__main__":
    test_ollama_integration()
