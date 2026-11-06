"""Check generated answers against their cited passages."""

import json
import logging
from collections.abc import Callable

from trauma_copilot.pipeline.model_call import create_with_retry


VERIFIER_MODEL = "@zotgpt-api-bedrock/us.anthropic.claude-sonnet-5-5"
VERIFIER_REASONING = None
VERIFIER_MAX_TOKENS = 2000

logger = logging.getLogger("trauma_copilot.verify")


def verify_answer(
    client,
    question: str,
    answer: str,
    numbered_context: str,
    on_retry: Callable[[], None] | None = None,
) -> dict:
    """Return whether each answer claim is grounded in its citation."""
    messages = [
        {
            "role": "system",
            "content": (
                "You are a strict grounding judge. Check that the answer addresses the "
                "question and that every claim in the answer is backed by the numbered "
                "passage cited for that claim. If any claim is not backed by its cited "
                "passage, mark the answer unsupported. Every passage comes from an EAST "
                "practice management guideline, so attributing a claim to EAST is not "
                "itself an unsupported claim. Do not rewrite the answer. "
                'Return JSON only: {"supported": true|false, "reason": "<one sentence>"}.'
            ),
        },
        {
            "role": "user",
            "content": (
                f"Question:\n{question}\n\nAnswer:\n{answer}\n\n"
                f"Numbered passages:\n{numbered_context}"
            ),
        },
    ]
    try:
        verifier_args = {
            "model": VERIFIER_MODEL,
            "messages": messages,
            "temperature": 0,
            "max_completion_tokens": VERIFIER_MAX_TOKENS,
        }
        if VERIFIER_REASONING is not None:
            verifier_args["reasoning_effort"] = VERIFIER_REASONING
        response = create_with_retry(client, on_retry=on_retry, **verifier_args)
        content = response.choices[0].message.content.strip()
        if content.startswith("```"):
            content = content.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
        start = content.find("{")
        if start < 0:
            raise ValueError("No JSON object in verifier response")
        verdict, _ = json.JSONDecoder().raw_decode(content[start:])
        if not isinstance(verdict, dict):
            raise ValueError("Verifier response is not an object")
        if type(verdict.get("supported")) is not bool or not isinstance(verdict.get("reason"), str):
            raise ValueError("Verifier response has invalid fields")
        if not verdict["reason"].strip():
            raise ValueError("Verifier response has no reason")
        result = {"supported": verdict["supported"], "reason": verdict["reason"].strip()}
    # If the check itself breaks, show the fallback, never an unchecked answer.
    except Exception as exc:
        result = {"supported": False, "reason": f"Verifier failed: {type(exc).__name__}."}
    logger.info("Grounding verdict: supported=%s, reason=%s", result["supported"], result["reason"])
    return result
