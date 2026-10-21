"""Tests for the guideline answer API."""

from importlib import import_module
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from trauma_copilot.api.main import app


pipeline = import_module("trauma_copilot.pipeline.answer")
client = TestClient(app)


@pytest.fixture
def fake_pipeline(monkeypatch):
    """Replace external clients with local responses."""
    class FakeRetriever:
        def retrieve(self, query, k):
            assert k == 5
            return [
                {"doc_title": "First.pdf", "page_number": 2, "content": "First passage"},
                {"doc_title": "Second.pdf", "page_number": 7, "content": "Second passage"},
                {"doc_title": "Third.pdf", "page_number": 9, "content": "Third passage"},
                {"doc_title": "Fourth.pdf", "page_number": 11, "content": "Fourth passage"},
            ]

    class FakeCompletions:
        answer = ""

        def create(self, *, model, messages, temperature):
            assert model == pipeline.MODEL
            assert temperature == 0
            assert "[3] Third.pdf, page 9" in messages[0]["content"]
            return SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content=self.answer))]
            )

    completions = FakeCompletions()
    fake_client = SimpleNamespace(chat=SimpleNamespace(completions=completions))
    monkeypatch.setattr(pipeline, "LlamaCloudRetriever", FakeRetriever)
    monkeypatch.setattr(pipeline, "Portkey", lambda **kwargs: fake_client)
    pipeline._get_retriever.cache_clear()
    pipeline._get_portkey_client.cache_clear()
    yield completions
    pipeline._get_retriever.cache_clear()
    pipeline._get_portkey_client.cache_clear()


def test_cited_answer_keeps_original_numbers(fake_pipeline):
    fake_pipeline.answer = "Use the first and third passages [3] [1]."

    response = client.post("/api/ask", json={"question": "What is recommended?"})

    assert response.status_code == 200
    assert response.json() == {
        "question": "What is recommended?",
        "found": True,
        "answer": fake_pipeline.answer,
        "citations": [
            {"n": 1, "doc_title": "First", "page_number": 2},
            {"n": 3, "doc_title": "Third", "page_number": 9},
        ],
    }


def test_grouped_citations_include_every_source(fake_pipeline):
    fake_pipeline.answer = "Use the cited passages [2, 4] and [1]."

    response = client.post("/api/ask", json={"question": "What is recommended?"})

    assert response.status_code == 200
    assert response.json() == {
        "question": "What is recommended?",
        "found": True,
        "answer": fake_pipeline.answer,
        "citations": [
            {"n": 1, "doc_title": "First", "page_number": 2},
            {"n": 2, "doc_title": "Second", "page_number": 7},
            {"n": 4, "doc_title": "Fourth", "page_number": 11},
        ],
    }


@pytest.mark.parametrize("answer", ["No sources apply.", f"{pipeline.FALLBACK} [1]"])
def test_unfounded_answer_has_no_citations(fake_pipeline, answer):
    fake_pipeline.answer = answer

    response = client.post("/api/ask", json={"question": "What is recommended?"})

    assert response.status_code == 200
    assert response.json()["found"] is False
    assert response.json()["citations"] == []


@pytest.mark.parametrize("question", ["", "   "])
def test_empty_question_returns_422(question):
    response = client.post("/api/ask", json={"question": question})

    assert response.status_code == 422


def test_pipeline_error_returns_502(monkeypatch):
    def fail(question):
        raise RuntimeError("secret key value")

    ask_route = import_module("trauma_copilot.api.routes.ask")
    monkeypatch.setattr(ask_route, "answer_question", fail)

    response = client.post("/api/ask", json={"question": "What is recommended?"})

    assert response.status_code == 502
    assert response.json() == {"detail": "Unable to answer the question."}


def test_health_returns_ok():
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "backend"}
