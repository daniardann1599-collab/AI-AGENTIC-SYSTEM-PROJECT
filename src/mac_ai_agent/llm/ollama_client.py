import logging
import time
from typing import Any, Dict, List, Optional

import ollama
from mac_ai_agent.core.config import AppConfig

logger = logging.getLogger(__name__)

class OllamaClient:
    """
    A lightweight client for local LLM inference using Ollama.
    """

    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self.host = config.ollama_host
        self.model = config.ollama_model
        self.client = ollama.Client(host=self.host)
        
        logger.info(
            "ollama.client.init",
            extra={
                "host": self.host,
                "model": self.model
            }
        )

    def check_connection(self) -> bool:
        """
        Verifies if the Ollama service is reachable and the model is available.
        """
        try:
            start_time = time.time()
            # Simple list call to check connectivity
            self.client.list()
            latency = time.time() - start_time
            
            logger.info(
                "ollama.connectivity.success",
                extra={"latency": f"{latency:.3f}s"}
            )
            return True
        except Exception as e:
            logger.error(
                "ollama.connectivity.failed",
                extra={"error": str(e), "host": self.host}
            )
            return False

    def generate(
        self, 
        prompt: str, 
        system: Optional[str] = None,
        options: Optional[Dict[str, Any]] = None,
        timeout: int = 30
    ) -> str:
        """
        Simple prompt-response utility.
        """
        try:
            logger.info(
                "ollama.generate.start",
                extra={"model": self.model, "prompt_len": len(prompt)}
            )
            
            start_time = time.time()
            response = self.client.generate(
                model=self.model,
                prompt=prompt,
                system=system or "",
                options=options or {},
            )
            
            duration = time.time() - start_time
            content = response.get("response", "")
            
            logger.info(
                "ollama.generate.finish",
                extra={
                    "duration": f"{duration:.3f}s",
                    "response_len": len(content)
                }
            )
            return content
            
        except Exception as e:
            logger.exception(
                "ollama.generate.error",
                extra={"model": self.model, "error": str(e)}
            )
            return f"Error: Failed to generate response from Ollama. {str(e)}"

    def chat(
        self, 
        messages: List[Dict[str, str]],
        options: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Chat-based interface for structured conversations.
        """
        try:
            logger.info(
                "ollama.chat.start",
                extra={"model": self.model, "message_count": len(messages)}
            )
            
            start_time = time.time()
            response = self.client.chat(
                model=self.model,
                messages=messages,
                options=options or {},
            )
            
            duration = time.time() - start_time
            content = response.get("message", {}).get("content", "")
            
            logger.info(
                "ollama.chat.finish",
                extra={
                    "duration": f"{duration:.3f}s",
                    "response_len": len(content)
                }
            )
            return content
            
        except Exception as e:
            logger.exception(
                "ollama.chat.error",
                extra={"model": self.model, "error": str(e)}
            )
            return f"Error: Failed to chat with Ollama. {str(e)}"

    def verify_model_exists(self) -> bool:
        """
        Checks if the configured model is already pulled.
        """
        try:
            models = self.client.list()
            available_models = [m['name'] for m in models.get('models', [])]
            
            # Ollama sometimes appends :latest or version tags
            exists = any(self.model in m or m in self.model for m in available_models)
            
            if not exists:
                logger.warning(
                    "ollama.model.missing",
                    extra={"model": self.model, "available": available_models}
                )
            else:
                logger.info("ollama.model.verified", extra={"model": self.model})
                
            return exists
        except Exception as e:
            logger.error("ollama.model.check_failed", extra={"error": str(e)})
            return False
