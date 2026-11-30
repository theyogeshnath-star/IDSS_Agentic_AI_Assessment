"""Settings and environment management for the AI Business Assistant."""

import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    """Central configuration for microservices, Ollama LLM, and execution parameters."""

    # Microservices Endpoints
    customer_service_url: str = os.getenv("CUSTOMER_SERVICE_URL", "http://localhost:8001").rstrip("/")
    product_service_url: str = os.getenv("PRODUCT_SERVICE_URL", "http://localhost:8002").rstrip("/")
    order_service_url: str = os.getenv("ORDER_SERVICE_URL", "http://localhost:8003").rstrip("/")

    # Ollama LLM
    ollama_url: str = os.getenv("OLLAMA_URL", "http://localhost:11434/api/chat")
    ollama_tags_url: str = os.getenv("OLLAMA_TAGS_URL", "http://localhost:11434/api/tags")
    ollama_model: str = os.getenv("OLLAMA_MODEL", "llama3.2:3b")

    # Timeouts & Iteration Guards
    api_timeout_seconds: float = float(os.getenv("API_TIMEOUT_SECONDS", "10.0"))
    ollama_timeout_seconds: float = float(os.getenv("OLLAMA_TIMEOUT_SECONDS", "120.0"))
    max_tool_iterations: int = int(os.getenv("MAX_TOOL_ITERATIONS", "8"))


settings = Settings()
