"""Tests for verifier response parsing."""

from types import SimpleNamespace

from trauma_copilot.pipeline.verify import verify_answer


def test_verifier_accepts_fenced_json():
    content = '```json\n{"supported": true, "reason": "The claim is supported."}\n```'
    completions = SimpleNamespace(
        create=lambda **kwargs: SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=content))]
        )
    )
    client = SimpleNamespace(chat=SimpleNamespace(completions=completions))

    result = verify_answer(client, "Question?", "Answer [1].", "[1] Passage")

    assert result == {"supported": True, "reason": "The claim is supported."}


def test_verifier_rejects_invalid_fields():
    content = '{"supported": "true", "reason": "The claim is supported."}'
    completions = SimpleNamespace(
        create=lambda **kwargs: SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=content))]
        )
    )
    client = SimpleNamespace(chat=SimpleNamespace(completions=completions))

    result = verify_answer(client, "Question?", "Answer [1].", "[1] Passage")

    assert result["supported"] is False
