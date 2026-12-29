"""Tests for optional access password auth and GeminiProvider configuration."""

import pytest
from app.core.config import app_settings
from app.providers.gemini_provider import GeminiProvider
from app.providers.groq_provider import GroqProvider


def test_auth_disabled_by_default(test_client):
    client, _ = test_client
    resp = client.get("/api/auth/status")
    assert resp.status_code == 200
    assert resp.json()["auth_required"] is False


def test_auth_middleware_when_password_set(test_client, monkeypatch):
    client, _ = test_client
    monkeypatch.setattr(app_settings, "ACCESS_PASSWORD", "secret123")

    assert client.get("/api/auth/status").json()["auth_required"] is True
    assert client.get("/api/subjects").status_code == 401

    bad = client.post("/api/auth/login", json={"password": "wrong"})
    assert bad.status_code == 401

    ok = client.post("/api/auth/login", json={"password": "secret123"})
    assert ok.status_code == 200
    token = ok.json()["token"]

    auth_resp = client.get("/api/subjects", headers={"Authorization": f"Bearer {token}"})
    assert auth_resp.status_code == 200


@pytest.mark.asyncio
async def test_gemini_provider_status_missing_key():
    prov = GeminiProvider(api_key="", model="gemini-2.5-flash")
    st = await prov.get_status()
    assert st.available is False
    assert "Clé API" in st.message


@pytest.mark.asyncio
async def test_groq_provider_status_missing_key():
    prov = GroqProvider(api_key="", model="llama-3.3-70b-versatile")
    st = await prov.get_status()
    assert st.available is False
    assert "Groq" in st.message
