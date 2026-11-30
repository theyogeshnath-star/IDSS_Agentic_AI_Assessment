"""Product Service API Client."""

from typing import Any, Optional
from integrations.base_client import BaseServiceClient
from config.settings import settings


class ProductClient(BaseServiceClient):
    """Client for the Product Microservice (Port 8002)."""

    def __init__(self, base_url: Optional[str] = None, timeout: Optional[float] = None) -> None:
        url = base_url or settings.product_service_url
        super().__init__(service_name="Product Service", base_url=url, timeout=timeout)

    def create_product(
        self,
        name: str,
        sku: str,
        price: float,
        stock_quantity: int = 0,
        category: Optional[str] = None,
        description: Optional[str] = None,
        is_available: bool = True,
    ) -> dict[str, Any]:
        """Create a new product."""
        payload: dict[str, Any] = {
            "name": name,
            "sku": sku,
            "price": price,
            "stock_quantity": stock_quantity,
            "category": category,
            "description": description,
            "is_available": is_available,
        }
        res = self.request("POST", "/products/", json_data=payload)
        if res["success"]:
            return {"success": True, "product": res["data"]}
        return res

    def get_product(self, product_id: int) -> dict[str, Any]:
        """Retrieve a product by ID."""
        res = self.request("GET", f"/products/{product_id}")
        if res["success"]:
            return {"success": True, "product": res["data"]}
        return res

    def list_products(self, skip: int = 0, limit: int = 100) -> dict[str, Any]:
        """List all products with pagination."""
        res = self.request("GET", "/products/", params={"skip": skip, "limit": limit})
        if res["success"]:
            return {"success": True, "products": res["data"]}
        return res

    def search_products(
        self,
        query: Optional[str] = None,
        max_price: Optional[float] = None,
        category: Optional[str] = None,
        limit: int = 100,
    ) -> dict[str, Any]:
        """Search products by name, category, or price constraints."""
        list_res = self.list_products(skip=0, limit=limit)
        if not list_res["success"]:
            return list_res

        products = list_res.get("products", [])
        filtered = []

        q = query.strip().casefold() if query else None
        cat = category.strip().casefold() if category else None

        for item in products:
            # Query match across name, description, category, and sku
            if q:
                name_match = q in item.get("name", "").casefold()
                desc_match = q in (item.get("description") or "").casefold()
                cat_match = q in (item.get("category") or "").casefold()
                sku_match = q in (item.get("sku") or "").casefold()
                if not (name_match or desc_match or cat_match or sku_match):
                    continue

            # Category filter
            if cat and cat not in (item.get("category") or "").casefold():
                continue

            # Price constraint filter
            if max_price is not None and item.get("price", 0.0) > max_price:
                continue

            filtered.append(item)

        return {"success": True, "products": filtered}

    def update_product(self, product_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        """Fully replace an existing product record (PUT)."""
        res = self.request("PUT", f"/products/{product_id}", json_data=payload)
        if res["success"]:
            return {"success": True, "product": res["data"]}
        return res

    def patch_product(self, product_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        """Partially update an existing product record (PATCH)."""
        res = self.request("PATCH", f"/products/{product_id}", json_data=payload)
        if res["success"]:
            return {"success": True, "product": res["data"]}
        return res

    def delete_product(self, product_id: int) -> dict[str, Any]:
        """Delete a product record (DELETE)."""
        res = self.request("DELETE", f"/products/{product_id}")
        if res["success"]:
            return {"success": True, "product": res["data"]}
        return res


product_client = ProductClient()
