"""Order Service API Client."""

from typing import Any, Optional
from integrations.base_client import BaseServiceClient
from config.settings import settings


class OrderClient(BaseServiceClient):
    """Client for the Order Microservice (Port 8003)."""

    def __init__(self, base_url: Optional[str] = None, timeout: Optional[float] = None) -> None:
        url = base_url or settings.order_service_url
        super().__init__(service_name="Order Service", base_url=url, timeout=timeout)

    def create_order(
        self,
        customer_id: int,
        items: list[dict[str, Any]],
        shipping_address: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> dict[str, Any]:
        """Create an order with line items."""
        payload: dict[str, Any] = {
            "customer_id": customer_id,
            "items": items,
            "shipping_address": shipping_address,
            "notes": notes,
        }
        res = self.request("POST", "/orders/", json_data=payload)
        if res["success"]:
            return {"success": True, "order": res["data"]}
        return res

    def get_order(self, order_id: int) -> dict[str, Any]:
        """Retrieve an order by ID (includes line items)."""
        res = self.request("GET", f"/orders/{order_id}")
        if res["success"]:
            return {"success": True, "order": res["data"]}
        return res

    def list_orders(self, skip: int = 0, limit: int = 100) -> dict[str, Any]:
        """List all orders with pagination."""
        res = self.request("GET", "/orders/", params={"skip": skip, "limit": limit})
        if res["success"]:
            return {"success": True, "orders": res["data"]}
        return res

    def get_orders_by_customer(self, customer_id: int, skip: int = 0, limit: int = 100) -> dict[str, Any]:
        """List all orders placed by a specific customer."""
        res = self.request("GET", f"/orders/customer/{customer_id}", params={"skip": skip, "limit": limit})
        if res["success"]:
            return {"success": True, "orders": res["data"]}
        return res

    def update_order(self, order_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        """Fully replace an existing order's status or shipping details (PUT)."""
        res = self.request("PUT", f"/orders/{order_id}", json_data=payload)
        if res["success"]:
            return {"success": True, "order": res["data"]}
        return res

    def patch_order(self, order_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        """Partially update an existing order's status or shipping details (PATCH)."""
        res = self.request("PATCH", f"/orders/{order_id}", json_data=payload)
        if res["success"]:
            return {"success": True, "order": res["data"]}
        return res

    def delete_order(self, order_id: int) -> dict[str, Any]:
        """Delete an order record (DELETE)."""
        res = self.request("DELETE", f"/orders/{order_id}")
        if res["success"]:
            return {"success": True, "order": res["data"]}
        return res


order_client = OrderClient()
