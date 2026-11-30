"""Shared HTTP transport for the business-service API tools."""

from typing import Any

import httpx

from config.settings import settings


def api_request(
    base_url: str,
    path: str,
    *,
    method: str = "GET",
    params: dict[str, Any] | None = None,
    payload: dict[str, Any] | None = None,
    service_name: str,
) -> dict[str, Any]:
    """Call a service endpoint and return a consistent, explicit result."""
    url = f"{base_url.rstrip('/')}/{path.lstrip('/')}"

    try:
        response = httpx.request(
            method,
            url,
            params=params,
            json=payload,
            timeout=settings.api_timeout_seconds,
        )
    except httpx.TimeoutException:
        return {
            "success": False,
            "message": f"{service_name} service request timed out.",
        }
    except httpx.InvalidURL as error:
        return {
            "success": False,
            "message": f"{service_name} service URL is invalid: {error}",
        }
    except httpx.RequestError as error:
        return {
            "success": False,
            "message": f"{service_name} service connection error: {error}",
        }

    if response.is_error:
        detail = ""
        try:
            body = response.json()
        except ValueError:
            body = None
        if isinstance(body, dict) and body.get("detail") is not None:
            detail = f": {body['detail']}"
        return {
            "success": False,
            "message": (
                f"{service_name} API error ({response.status_code}){detail}"
            ),
            "status_code": response.status_code,
        }

    if response.status_code == 204 or not response.content:
        return {"success": True, "data": None}

    try:
        data = response.json()
    except ValueError:
        return {
            "success": False,
            "message": f"{service_name} API returned invalid JSON.",
            "status_code": response.status_code,
        }

    return {"success": True, "data": data}


def keyed_result(
    result: dict[str, Any],
    key: str,
) -> dict[str, Any]:
    """Return API data under the resource key expected by agent tools."""
    if not result["success"]:
        return result
    return {"success": True, key: result["data"]}
