"""Customer Service API Client."""

from typing import Any, Optional
from integrations.base_client import BaseServiceClient
from config.settings import settings


class CustomerClient(BaseServiceClient):
    """Client for the Customer Microservice (Port 8001)."""

    def __init__(self, base_url: Optional[str] = None, timeout: Optional[float] = None) -> None:
        url = base_url or settings.customer_service_url
        super().__init__(service_name="Customer Service", base_url=url, timeout=timeout)

    def create_customer(
        self,
        name: str,
        email: str,
        phone: Optional[str] = None,
        address: Optional[str] = None,
        is_active: bool = True,
    ) -> dict[str, Any]:
        """Create a new customer."""
        payload: dict[str, Any] = {
            "name": name,
            "email": email,
            "phone": phone,
            "address": address,
            "is_active": is_active,
        }
        res = self.request("POST", "/customers/", json_data=payload)
        if res["success"]:
            return {"success": True, "customer": res["data"]}
        return res

    def get_customer(self, customer_id: int) -> dict[str, Any]:
        """Retrieve a customer by ID."""
        res = self.request("GET", f"/customers/{customer_id}")
        if res["success"]:
            return {"success": True, "customer": res["data"]}
        return res

    def list_customers(self, skip: int = 0, limit: int = 100) -> dict[str, Any]:
        """List all customers with pagination."""
        res = self.request("GET", "/customers/", params={"skip": skip, "limit": limit})
        if res["success"]:
            return {"success": True, "customers": res["data"]}
        return res

    def update_customer(self, customer_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        """Fully replace an existing customer record (PUT)."""
        res = self.request("PUT", f"/customers/{customer_id}", json_data=payload)
        if res["success"]:
            return {"success": True, "customer": res["data"]}
        return res

    def patch_customer(self, customer_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        """Partially update an existing customer record (PATCH)."""
        res = self.request("PATCH", f"/customers/{customer_id}", json_data=payload)
        if res["success"]:
            return {"success": True, "customer": res["data"]}
        return res

    def delete_customer(self, customer_id: int) -> dict[str, Any]:
        """Delete a customer record (DELETE)."""
        res = self.request("DELETE", f"/customers/{customer_id}")
        if res["success"]:
            return {"success": True, "customer": res["data"]}
        return res


customer_client = CustomerClient()
