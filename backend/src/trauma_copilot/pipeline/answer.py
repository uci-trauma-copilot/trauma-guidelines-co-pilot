"""Answer questions using retrieved EAST guideline passages."""

import logging
import os
import re
import time
from collections.abc import Callable
from functools import lru_cache
from pathlib import Path
from urllib.parse import quote

from dotenv import load_dotenv
from portkey_ai import Portkey

# from backend.src.trauma_copilot.retrieval.llama_cloud_retriever import LlamaCloudRetriever

from trauma_copilot.retrieval.llama_cloud_retriever import LlamaCloudRetriever
from trauma_copilot.pipeline.model_call import create_with_retry
from trauma_copilot.pipeline.verify import verify_answer


logger = logging.getLogger("trauma_copilot.answer")

FALLBACK = "No applicable recommendation was identified in the EAST guidelines."
GENERATOR_MODEL = "@zotgpt-api-gemini/gemini-3.8-flash"
GENERATOR_REASONING = "low"
GENERATOR_MAX_TOKENS = 2000
CITATION_GROUP = re.compile(r"\[\s*\d+(?:\s*,\s*\d+)*\s*\]")
GUIDELINE_PDF_DIR = Path(__file__).resolve().parents[4] / "east_trauma_pdfs"


@lru_cache(maxsize=1)
def _get_retriever(portkey_client: Portkey) -> LlamaCloudRetriever:
    """Create the retriever when the first question arrives."""
    load_dotenv()
    return LlamaCloudRetriever(portkey_client=portkey_client)


@lru_cache(maxsize=1)
def _get_portkey_client() -> Portkey:
    """Create the Portkey client when the first question arrives."""
    load_dotenv()
    client = Portkey(api_key=os.environ.get("PORTKEY_API_KEY"))
    # Turn off the SDK's silent retry. create_with_retry retries so the page can show it.
    client.openai_client.max_retries = 0
    return client


def _pdf_url(doc_title: str, page_number: int) -> str | None:
    """Return the link that opens a guideline at its page, if we have that PDF."""
    file_name = f"{doc_title}.pdf"
    if not (GUIDELINE_PDF_DIR / file_name).is_file():
        return None
    return f"/api/guideline-pdfs/{quote(file_name)}#page={page_number}"


def _page_image_url(doc_title: str, page_number: int) -> str | None:
    """Return the link to a picture of the cited page, if we have that PDF."""
    file_name = f"{doc_title}.pdf"
    if not (GUIDELINE_PDF_DIR / file_name).is_file():
        return None
    return f"/api/guideline-pages/{quote(file_name)}/{page_number}"


def _renumber_citations(answer_text: str, citations: list[dict]) -> tuple[str, list[dict]]:
    """Number the cited sources 1, 2, 3 in the answer and the source list."""
    new_numbers = {citation["n"]: new for new, citation in enumerate(citations, start=1)}

    def renumber_group(group: re.Match) -> str:
        return re.sub(
            r"\d+",
            lambda number: str(new_numbers.get(int(number.group()), number.group())),
            group.group(),
        )

    renumbered = [{**citation, "n": new_numbers[citation["n"]]} for citation in citations]
    return CITATION_GROUP.sub(renumber_group, answer_text), renumbered


def answer_question(question: str, on_step: Callable[[str], None] | None = None) -> dict:
    """Return an answer and only the guideline passages it cites.

    on_step, if given, is called with "searching", "writing" and "verifying"
    as each stage starts, and with "retrying" when a model call is tried again,
    so the UI can show progress.
    """
    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    started = time.monotonic()

    def step(name: str) -> None:
        logger.info("Step %s at %.1f s", name, time.monotonic() - started)
        if on_step is not None:
            on_step(name)

    portkey_client = _get_portkey_client()
    retriever = _get_retriever(portkey_client)

    step("searching")
    # retrieved_data = retriever.retrieve(query=question, k=5)
    alternate_queries, retrieved_data = retriever.retrieve_with_rrf(query=question, k=5, num_queries=3)
    context_docs = []
    for chunk in retrieved_data:
        page = chunk.get("page_number")
        if not chunk.get("content") or type(page) not in (int, str):
            continue
        try:
            page_number = int(page)
        except ValueError:
            continue
        if page_number > 0:
            context_docs.append({**chunk, "page_number": page_number})

    if not context_docs:
        return {
            "question": question,
            "found": False,
            "answer": FALLBACK,
            "citations": [],
            "review": None,
        }
    context_text = "\n\n".join(
        f'[{number}] {doc.get("doc_title") or "Unknown"}, page {doc["page_number"]}\n{doc["content"]}'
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
    response = create_with_retry(portkey_client, on_retry=lambda: step("retrying"), **generator_args)
    answer_text = response.choices[0].message.content
    citation_groups = CITATION_GROUP.findall(answer_text)
    cited_numbers = {
        int(number)
        for group in citation_groups
        for number in re.findall(r"\d+", group)
    }
    citations = []
    for number, doc in enumerate(context_docs, start=1):
        if number not in cited_numbers:
            continue
        doc_title = re.sub(r"\.pdf$", "", doc.get("doc_title") or "Unknown", flags=re.IGNORECASE)
        page_number = doc["page_number"]
        citations.append(
            {
                "n": number,
                "doc_title": doc_title,
                "page_number": page_number,
                "pdf_url": _pdf_url(doc_title, page_number),
                "image_url": _page_image_url(doc_title, page_number),
            }
        )
    found = FALLBACK not in answer_text and bool(citations)
    # Only real answers get checked. The fallback makes no claims.
    review = None
    if found:
        step("verifying")
        review = verify_answer(
            portkey_client, question, answer_text, context_text, on_retry=lambda: step("retrying")
        )
    if review is not None and not review["supported"]:
        found = False
        answer_text = FALLBACK
        citations = []
    # After the verifier, which checks the numbers against the retrieved passages.
    if found:
        answer_text, citations = _renumber_citations(answer_text, citations)
    return {
        "question": question,
        "found": found,
        "answer": answer_text,
        "citations": citations if found else [],
        "review": review,
    }
