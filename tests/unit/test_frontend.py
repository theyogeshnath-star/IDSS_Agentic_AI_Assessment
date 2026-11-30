"""Unit tests for Streamlit frontend modules and components."""

import httpx
import pytest
from frontend.styles import apply_styles
from frontend.components import render_service_pill, render_hero_section
from frontend.chat_interface import check_services_health


class TestFrontendStylesAndComponents:
    """Tests for UI styling and visual components."""

    def test_apply_styles_returns_custom_css(self) -> None:
        css = apply_styles()
        assert "<style>" in css
        assert "#ffffff" in css  # Pure white background
        assert "#000000" in css or "#111111" in css  # Black text and user bubble
        assert "#e5e5ea" in css  # Subtle grey border
        assert "#f7f7f8" in css or "#fafafc" in css  # Soft light-grey surface

    def test_check_services_health_mapping(self, monkeypatch: pytest.MonkeyPatch) -> None:
        def fake_get(client_self, url, **kwargs):
            if "8001" in str(url) or "8002" in str(url):
                return httpx.Response(200, json={"status": "ok"})
            raise httpx.ConnectError("Offline", request=httpx.Request("GET", str(url)))

        monkeypatch.setattr(httpx.Client, "get", fake_get)
        health = check_services_health()

        assert health["Customer Service"] is True
        assert health["Product Service"] is True
        assert health["Order Service"] is False
        assert health["Ollama LLM"] is False
