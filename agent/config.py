"""Environment-backed configuration for the agent and its service clients."""

from config.settings import settings

CUSTOMER_SERVICE_URL = settings.customer_service_url
PRODUCT_SERVICE_URL = settings.product_service_url
ORDER_SERVICE_URL = settings.order_service_url
OLLAMA_URL = settings.ollama_url
OLLAMA_MODEL = settings.ollama_model
API_TIMEOUT_SECONDS = settings.api_timeout_seconds
OLLAMA_TIMEOUT_SECONDS = settings.ollama_timeout_seconds
