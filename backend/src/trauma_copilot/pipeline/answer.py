"""Answer questions using retrieved EAST guideline passages."""

import os
import re
from collections.abc import Callable
from functools import lru_cache

from dotenv import load_dotenv
from portkey_ai import Portkey

# from backend.src.trauma_copilot.retrieval.llama_cloud_retriever import LlamaCloudRetriever

from trauma_copilot.retrieval.llama_cloud_retriever import LlamaCloudRetriever
from trauma_copilot.pipeline.verify import verify_answer


FALLBACK = "No applicable recommendation was identified in the EAST guidelines."
GENERATOR_MODEL = "@zotgpt-api-gemini/gemini-3.8-flash"
GENERATOR_REASONING = "low"
GENERATOR_MAX_TOKENS = 2000


@lru_cache(maxsize=1)
def _get_retriever(portkey_client: Portkey) -> LlamaCloudRetriever:
    """Create the retriever when the first question arrives."""
    load_dotenv()
    return LlamaCloudRetriever(portkey_client=portkey_client)


@lru_cache(maxsize=1)
def _get_portkey_client() -> Portkey:
    """Create the Portkey client when the first question arrives."""
    load_dotenv()
    return Portkey(api_key=os.environ.get("PORTKEY_API_KEY"))


def answer_question(question: str, on_step: Callable[[str], None] | None = None) -> dict:
    """Return an answer and only the guideline passages it cites.

    on_step, if given, is called with "searching", "writing" and "verifying"
    as each stage starts, so the UI can show progress.
    """
    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    def step(name: str) -> None:
        if on_step is not None:
            on_step(name)

    portkey_client = _get_portkey_client()
    retriever = _get_retriever(portkey_client)

    step("searching")
    # retrieved_data = retriever.retrieve(query=question, k=5)
    alternate_queries, retrieved_data = retriever.retrieve_with_rrf(query=question, k=5, num_queries=3)
    context_docs = [chunk for chunk in retrieved_data if chunk.get("content")]
    context_text = "\n\n".join(
        f'[{number}] {doc.get("doc_title") or "Unknown"}, page {doc.get("page_number") or "Unknown"}\n{doc["content"]}'
        for number, doc in enumerate(context_docs, start=1)
    )
    system_message = (
        "You are a medical assistant providing answers based strictly on the provided "
        "Eastern Association for the Surgery of Trauma (EAST) guidelines.\n"
        "Cite the sources you use with their bracket numbers, such as [1].\n"
        f"If the answer is not contained within the context, you must explicitly state: '{FALLBACK}'\n\n"
        f"Context:\n{context_text}"
    )

    generator_args = {
        "model": GENERATOR_MODEL,
        "messages": [
            {"role": "system", "content": system_message},
            {"role": "user", "content": question},
        ],
        "temperature": 0,
        "max_completion_tokens": GENERATOR_MAX_TOKENS,
    }
    if GENERATOR_REASONING is not None:
        generator_args["reasoning_effort"] = GENERATOR_REASONING
    step("writing")
    response = portkey_client.chat.completions.create(**generator_args)
    answer_text = response.choices[0].message.content
    citation_groups = re.findall(r"\[\s*\d+(?:\s*,\s*\d+)*\s*\]", answer_text)
    cited_numbers = {
        int(number)
        for group in citation_groups
        for number in re.findall(r"\d+", group)
    }
    citations = [
        {
            "n": number,
            "doc_title": re.sub(r"\.pdf$", "", doc.get("doc_title") or "Unknown", flags=re.IGNORECASE),
            "page_number": int(doc["page_number"]),
        }
        for number, doc in enumerate(context_docs, start=1)
        if number in cited_numbers
    ]
    found = FALLBACK not in answer_text and bool(citations)
    # Only real answers get checked. The fallback makes no claims.
    review = None
    if found:
        step("verifying")
        review = verify_answer(portkey_client, question, answer_text, context_text)
    if review is not None and not review["supported"]:
        found = False
        answer_text = FALLBACK
        citations = []
    return {
        "question": question,
        "found": found,
        "answer": answer_text,
        "citations": citations if found else [],
        "review": review,
    }
