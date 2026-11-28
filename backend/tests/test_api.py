"""Tests for the guideline answer API."""

import json
from importlib import import_module
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from trauma_copilot.api.main import app


pipeline = import_module("trauma_copilot.pipeline.answer")
verify = import_module("trauma_copilot.pipeline.verify")
model_call = import_module("trauma_copilot.pipeline.model_call")
client = TestClient(app)
SUPPORTED_REVIEW = {"supported": True, "reason": "The cited passages support the answer."}


@pytest.fixture(autouse=True)
def signed_in(monkeypatch):
    """The ask routes need a session, so every test here starts signed in."""
    monkeypatch.setenv("APP_PASSCODE", "test-passcode")
    assert client.post("/api/login", json={"passcode": "test-passcode"}).status_code == 204


@pytest.fixture
def fake_pipeline(monkeypatch):
    """Replace external clients with local responses."""
    extra_passages = []

    class FakeRetriever:
        def __init__(self, portkey_client=None):
            pass

        def retrieve_with_rrf(self, query, k, num_queries):
            return [query], self.retrieve(query, k)

        def retrieve(self, query, k):
            assert k == 5
            return [
                {"doc_title": "First.pdf", "page_number": 2, "content": "First passage"},
                {"doc_title": "Second.pdf", "page_number": 7, "content": "Second passage"},
                {"doc_title": "Third.pdf", "page_number": 9, "content": "Third passage"},
                {"doc_title": "Fourth.pdf", "page_number": 11, "content": "Fourth passage"},
                *extra_passages,
            ]

    class FakeCompletions:
        answer = ""
        extra_source_to_cite = None
        verifier_reply = '{"supported": true, "reason": "The cited passages support the answer."}'
        verifier_error = None
        verifier_calls = 0
        generator_failures = 0

        def create(self, **kwargs):
            assert kwargs["temperature"] == 0
            assert kwargs["timeout"] == model_call.MODEL_TIMEOUT_SECONDS
            if "grounding judge" in kwargs["messages"][0]["content"]:
                self.verifier_calls += 1
                assert kwargs["model"] == verify.VERIFIER_MODEL
                assert kwargs["max_completion_tokens"] == verify.VERIFIER_MAX_TOKENS
                assert "[3] Third.pdf, page 9" in kwargs["messages"][1]["content"]
                if self.verifier_error:
                    raise self.verifier_error
                content = self.verifier_reply
            else:
                assert kwargs["model"] == pipeline.GENERATOR_MODEL
                assert kwargs["max_completion_tokens"] == pipeline.GENERATOR_MAX_TOKENS
                assert kwargs["reasoning_effort"] == pipeline.GENERATOR_REASONING
                assert "[3] Third.pdf, page 9" in kwargs["messages"][0]["content"]
                if self.generator_failures:
                    self.generator_failures -= 1
                    raise TimeoutError("Model call timed out")
                content = self.answer
                if self.extra_source_to_cite and self.extra_source_to_cite in kwargs["messages"][0]["content"]:
                    content += " [5]"
            return SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content=content))]
            )

    completions = FakeCompletions()
    completions.extra_passages = extra_passages
    # A class, not a SimpleNamespace, because the cached _get_retriever hashes the client.
    class FakeClient:
        chat = SimpleNamespace(completions=completions)
        openai_client = SimpleNamespace()

    fake_client = FakeClient()
    monkeypatch.setattr(pipeline, "LlamaCloudRetriever", FakeRetriever)
    monkeypatch.setattr(pipeline, "Portkey", lambda **kwargs: fake_client)
    pipeline._get_retriever.cache_clear()
    pipeline._get_portkey_client.cache_clear()
    yield completions
    pipeline._get_retriever.cache_clear()
    pipeline._get_portkey_client.cache_clear()


def test_cited_sources_are_numbered_in_order(fake_pipeline):
    fake_pipeline.answer = "Use the first and third passages [3] [1]."

    response = client.post("/api/ask", json={"question": "What is recommended?"})

    assert response.status_code == 200
    assert response.json() == {
        "question": "What is recommended?",
        "found": True,
        "answer": "Use the first and third passages [2] [1].",
        "citations": [
            {"n": 1, "doc_title": "First", "page_number": 2, "pdf_url": None, "image_url": None},
            {"n": 2, "doc_title": "Third", "page_number": 9, "pdf_url": None, "image_url": None},
        ],
        "review": SUPPORTED_REVIEW,
    }


@pytest.mark.parametrize("endpoint", ["/api/ask", "/api/ask/stream"])
def test_passage_without_page_number_does_not_break_answer(fake_pipeline, endpoint):
    fake_pipeline.extra_passages.append(
        {"doc_title": "Unpaged.pdf", "page_number": None, "content": "Passage without a page"}
    )
    fake_pipeline.extra_source_to_cite = "[5] Unpaged.pdf"
    fake_pipeline.answer = "Use the first passage [1]."

    response = client.post(endpoint, json={"question": "What is recommended?"})

    assert response.status_code == 200, response.text
    result = (
        json.loads(response.text.splitlines()[-1])
        if endpoint.endswith("/stream")
        else response.json()
    )
    assert result.get("found") is True, result
    assert result["answer"] == "Use the first passage [1]."
    assert result["citations"] == [
        {"n": 1, "doc_title": "First", "page_number": 2, "pdf_url": None, "image_url": None},
    ]


def test_all_passages_without_page_numbers_return_fallback(fake_pipeline, monkeypatch):
    retriever = SimpleNamespace(
        retrieve_with_rrf=lambda **kwargs: (
            [],
            [{"doc_title": "Unpaged.pdf", "content": "Passage without a page"}],
        )
    )
    with monkeypatch.context() as patch:
        patch.setattr(pipeline, "_get_retriever", lambda client: retriever)
        response = client.post("/api/ask", json={"question": "What is recommended?"})

    assert response.status_code == 200, response.text
    assert response.json() == {
        "question": "What is recommended?",
        "found": False,
        "answer": pipeline.FALLBACK,
        "citations": [],
        "review": None,
    }


def test_a_lone_source_is_number_one(fake_pipeline):
    fake_pipeline.answer = "Use the fourth passage [4]."

    response = client.post("/api/ask", json={"question": "What is recommended?"})

    assert response.json()["answer"] == "Use the fourth passage [1]."
    assert response.json()["citations"] == [
        {"n": 1, "doc_title": "Fourth", "page_number": 11, "pdf_url": None, "image_url": None},
    ]


def test_cited_source_links_to_its_pdf_page(fake_pipeline, monkeypatch, tmp_path):
    (tmp_path / "Third.pdf").touch()
    monkeypatch.setattr(pipeline, "GUIDELINE_PDF_DIR", tmp_path)
    fake_pipeline.answer = "Use the first and third passages [1] [3]."

    response = client.post("/api/ask", json={"question": "What is recommended?"})

    assert [citation["pdf_url"] for citation in response.json()["citations"]] == [
        None,
        "/api/guideline-pdfs/Third.pdf#page=9",
    ]


def test_cited_source_has_its_page_image(fake_pipeline, monkeypatch, tmp_path):
    (tmp_path / "Third.pdf").touch()
    monkeypatch.setattr(pipeline, "GUIDELINE_PDF_DIR", tmp_path)
    fake_pipeline.answer = "Use the first and third passages [1] [3]."

    response = client.post("/api/ask", json={"question": "What is recommended?"})

    assert [citation["image_url"] for citation in response.json()["citations"]] == [
        None,
        "/api/guideline-pages/Third.pdf/9",
    ]


def test_guideline_page_image_is_served():
    response = client.get("/api/guideline-pages/Emergency%20Department%20Thoracotomy%20in%20Children.pdf/1")

    assert response.status_code == 200
    assert response.headers["content-type"] == "image/webp"
    assert response.content[8:12] == b"WEBP"


@pytest.mark.parametrize(
    "path",
    [
        "/api/guideline-pages/Emergency%20Department%20Thoracotomy%20in%20Children.pdf/0",
        "/api/guideline-pages/Emergency%20Department%20Thoracotomy%20in%20Children.pdf/9999",
        "/api/guideline-pages/Missing.pdf/1",
        "/api/guideline-pages/compose.yml/1",
    ],
)
def test_missing_guideline_page_is_not_found(path):
    assert client.get(path).status_code == 404


def test_guideline_pdf_is_served():
    response = client.get("/api/guideline-pdfs/Emergency%20Department%20Thoracotomy%20in%20Children.pdf")

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"


def test_grouped_citations_include_every_source(fake_pipeline):
    fake_pipeline.answer = "Use the cited passages [2, 4] and [1]."

    response = client.post("/api/ask", json={"question": "What is recommended?"})

    assert response.status_code == 200
    assert response.json() == {
        "question": "What is recommended?",
        "found": True,
        "answer": "Use the cited passages [2, 3] and [1].",
        "citations": [
            {"n": 1, "doc_title": "First", "page_number": 2, "pdf_url": None, "image_url": None},
            {"n": 2, "doc_title": "Second", "page_number": 7, "pdf_url": None, "image_url": None},
            {"n": 3, "doc_title": "Fourth", "page_number": 11, "pdf_url": None, "image_url": None},
        ],
        "review": SUPPORTED_REVIEW,
    }


@pytest.mark.parametrize("answer", ["No sources apply.", f"{pipeline.FALLBACK} [1]"])
def test_unfounded_answer_has_no_citations(fake_pipeline, answer):
    fake_pipeline.answer = answer

    response = client.post("/api/ask", json={"question": "What is recommended?"})

    assert response.status_code == 200
    assert response.json()["found"] is False
    assert response.json()["citations"] == []
    assert response.json()["review"] is None
    assert fake_pipeline.verifier_calls == 0


def test_unsupported_answer_uses_fallback(fake_pipeline):
    fake_pipeline.answer = "Use the first passage [1]."
    fake_pipeline.verifier_reply = '{"supported": false, "reason": "The claim is not supported."}'

    response = client.post("/api/ask", json={"question": "What is recommended?"})

    assert response.status_code == 200
    assert response.json() == {
        "question": "What is recommended?",
        "found": False,
        "answer": pipeline.FALLBACK,
        "citations": [],
        "review": {"supported": False, "reason": "The claim is not supported."},
    }


def test_garbage_verifier_reply_uses_fallback(fake_pipeline):
    fake_pipeline.answer = "Use the first passage [1]."
    fake_pipeline.verifier_reply = "garbage"

    response = client.post("/api/ask", json={"question": "What is recommended?"})

    assert response.status_code == 200
    assert response.json()["found"] is False
    assert response.json()["answer"] == pipeline.FALLBACK
    assert response.json()["citations"] == []
    assert response.json()["review"]["supported"] is False


def test_verifier_error_uses_fallback(fake_pipeline):
    fake_pipeline.answer = "Use the first passage [1]."
    fake_pipeline.verifier_error = RuntimeError("Verifier unavailable")

    response = client.post("/api/ask", json={"question": "What is recommended?"})

    assert response.status_code == 200
    assert response.json()["found"] is False
    assert response.json()["answer"] == pipeline.FALLBACK
    assert response.json()["citations"] == []
    assert response.json()["review"]["supported"] is False


def test_generator_timeout_retries_once_and_shows_the_step(fake_pipeline):
    fake_pipeline.answer = "Use the first passage [1]."
    fake_pipeline.generator_failures = 1
    steps = []

    result = pipeline.answer_question("What is recommended?", on_step=steps.append)

    assert steps == ["searching", "writing", "retrying", "verifying"]
    assert result["found"] is True


def test_second_generator_timeout_reaches_the_caller(fake_pipeline):
    fake_pipeline.generator_failures = 2

    response = client.post("/api/ask", json={"question": "What is recommended?"})

    assert response.status_code == 502


def test_verifier_retries_once_before_the_fallback(fake_pipeline):
    fake_pipeline.answer = "Use the first passage [1]."
    fake_pipeline.verifier_error = TimeoutError("Model call timed out")
    steps = []

    result = pipeline.answer_question("What is recommended?", on_step=steps.append)

    assert steps == ["searching", "writing", "verifying", "retrying"]
    assert fake_pipeline.verifier_calls == 2
    assert result["answer"] == pipeline.FALLBACK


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


def stream_lines(question):
    response = client.post("/api/ask/stream", json={"question": question})
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/x-ndjson")
    return [json.loads(line) for line in response.text.splitlines()]


def test_stream_sends_each_step_then_the_answer(fake_pipeline):
    fake_pipeline.answer = "Use the first passage [1]."

    lines = stream_lines("What is recommended?")

    assert lines[:3] == [{"step": "searching"}, {"step": "writing"}, {"step": "verifying"}]
    assert lines[3]["found"] is True
    assert lines[3]["citations"] == [{"n": 1, "doc_title": "First", "page_number": 2, "pdf_url": None, "image_url": None}]
    assert len(lines) == 4


def test_stream_skips_verifying_for_the_fallback(fake_pipeline):
    fake_pipeline.answer = pipeline.FALLBACK

    lines = stream_lines("What about burns?")

    assert lines[:2] == [{"step": "searching"}, {"step": "writing"}]
    assert lines[2]["found"] is False
    assert fake_pipeline.verifier_calls == 0


def test_stream_reports_a_pipeline_error_in_the_stream(monkeypatch):
    def fail(question, on_step=None):
        on_step("searching")
        raise RuntimeError("secret key value")

    ask_route = import_module("trauma_copilot.api.routes.ask")
    monkeypatch.setattr(ask_route, "answer_question", fail)

    lines = stream_lines("What is recommended?")

    assert lines == [{"step": "searching"}, {"error": "Unable to answer the question."}]


def test_stream_rejects_an_empty_question():
    response = client.post("/api/ask/stream", json={"question": "   "})

    assert response.status_code == 422


def test_health_returns_ok():
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "backend"}


def test_startup_warms_both_clients_after_failure(monkeypatch):
    main = import_module("trauma_copilot.api.main")
    calls = []

    def fail_retriever():
        calls.append("retriever")
        raise RuntimeError("Unavailable")

    def warm_portkey():
        calls.append("portkey")

    monkeypatch.setattr(main, "_get_retriever", fail_retriever)
    monkeypatch.setattr(main, "_get_portkey_client", warm_portkey)

    with TestClient(app) as startup_client:
        response = startup_client.get("/api/health")

    assert response.status_code == 200
    assert calls == ["retriever", "portkey"]
