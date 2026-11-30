"""Integrations package providing API clients for microservices."""

from integrations.base_client import BaseServiceClient
from integrations.customer_client import CustomerClient, customer_client
from integrations.product_client import ProductClient, product_client
from integrations.order_client import OrderClient, order_client

__all__ = [
    "BaseServiceClient",
    "CustomerClient",
    "customer_client",
    "ProductClient",
    "product_client",
    "OrderClient",
    "order_client",
]
