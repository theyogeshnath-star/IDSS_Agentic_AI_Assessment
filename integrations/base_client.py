"""Base HTTP client with robust error handling, timeouts, and status reporting."""

from typing import Any, Optional
import httpx
from config.settings import settings


class BaseServiceClient:
    """Reusable HTTP client wrapper for FastAPI microservices."""

    def __init__(self, service_name: str, base_url: str, timeout: Optional[float] = None) -> None:
        self.service_name = service_name
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout if timeout is not None else settings.api_timeout_seconds

    def request(
        self,
        method: str,
        path: str,
        *,
        params: Optional[dict[str, Any]] = None,
        json_data: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        """Execute an HTTP request and return a standardized result dictionary.

        Standardized format:
        {
            "success": bool,
            "data": Any (response body or None),
            "message": str,
            "status_code": int | None
        }
        """
        url = f"{self.base_url}/{path.lstrip('/')}"
        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.request(
                    method.upper(),
                    url,
                    params=params,
                    json=json_data,
                )
        except httpx.TimeoutException:
            return {
                "success": False,
                "data": None,
                "message": f"{self.service_name} request timed out after {self.timeout}s.",
                "status_code": None,
            }
        except httpx.InvalidURL as exc:
            return {
                "success": False,
                "data": None,
                "message": f"Invalid URL for {self.service_name}: {exc}",
                "status_code": None,
            }
        except httpx.RequestError as exc:
            return {
                "success": False,
                "data": None,
                "message": f"Connection error reaching {self.service_name}: {exc}",
                "status_code": None,
            }

        # Handle HTTP error responses (4xx, 5xx)
        if response.is_error:
            detail = ""
            try:
                err_body = response.json()
                if isinstance(err_body, dict) and "detail" in err_body:
                    detail = f": {err_body['detail']}"
            except ValueError:
                detail = f": {response.text[:200]}" if response.text else ""

            return {
                "success": False,
                "data": None,
                "message": f"{self.service_name} API error ({response.status_code}){detail}",
                "status_code": response.status_code,
            }

        # Parse success response
        if response.status_code == 204 or not response.content:
            return {
                "success": True,
                "data": None,
                "message": "Operation completed successfully.",
                "status_code": response.status_code,
            }

        try:
            body = response.json()
            return {
                "success": True,
                "data": body,
                "message": "Success",
                "status_code": response.status_code,
            }
        except ValueError:
            return {
                "success": False,
                "data": None,
                "message": f"{self.service_name} returned non-JSON response.",
                "status_code": response.status_code,
            }

    def check_health(self) -> dict[str, Any]:
        """Verify service health endpoint."""
        return self.request("GET", "/health")
