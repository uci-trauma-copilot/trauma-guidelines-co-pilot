"""Tests for the passcode login and the session it protects the ask routes with."""

from importlib import import_module

import pytest
from fastapi.testclient import TestClient

from trauma_copilot.api.main import app


auth = import_module("trauma_copilot.api.auth")
ask_route = import_module("trauma_copilot.api.routes.ask")


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("APP_PASSCODE", "right-passcode")
    monkeypatch.setattr(ask_route, "answer_question", lambda question, on_step=None: {
        "question": question, "found": False, "answer": "No match.", "citations": [], "review": None,
    })
    return TestClient(app)


def test_wrong_passcode_is_rejected(client):
    response = client.post("/api/login", json={"passcode": "wrong"})

    assert response.status_code == 401
    assert auth.SESSION_COOKIE not in response.cookies
    assert client.get("/api/session").json() == {"authenticated": False}


def test_right_passcode_sets_an_httponly_session_cookie(client):
    response = client.post("/api/login", json={"passcode": "right-passcode"})

    assert response.status_code == 204
    cookie = response.headers["set-cookie"].lower()
    assert "httponly" in cookie
    assert "samesite=strict" in cookie
    assert "right-passcode" not in cookie
    assert client.get("/api/session").json() == {"authenticated": True}


@pytest.mark.parametrize("path", ["/api/ask", "/api/ask/stream"])
def test_ask_needs_a_session(client, path):
    assert client.post(path, json={"question": "What is recommended?"}).status_code == 401

    client.post("/api/login", json={"passcode": "right-passcode"})

    assert client.post(path, json={"question": "What is recommended?"}).status_code == 200


def test_logout_ends_the_session(client):
    client.post("/api/login", json={"passcode": "right-passcode"})

    assert client.post("/api/logout").status_code == 204
    assert client.post("/api/ask", json={"question": "What is recommended?"}).status_code == 401


@pytest.mark.parametrize("cookie", ["", "garbage", "9999999999.forged"])
def test_a_forged_cookie_is_rejected(client, cookie):
    client.cookies.set(auth.SESSION_COOKIE, cookie)

    assert client.post("/api/ask", json={"question": "What is recommended?"}).status_code == 401


def test_changing_the_passcode_signs_everyone_out(client, monkeypatch):
    client.post("/api/login", json={"passcode": "right-passcode"})
    monkeypatch.setenv("APP_PASSCODE", "new-passcode")

    assert client.post("/api/ask", json={"question": "What is recommended?"}).status_code == 401


def test_nobody_gets_in_when_no_passcode_is_set(client, monkeypatch):
    monkeypatch.setenv("APP_PASSCODE", "")

    assert client.post("/api/login", json={"passcode": ""}).status_code == 401
    assert client.post("/api/ask", json={"question": "What is recommended?"}).status_code == 401
