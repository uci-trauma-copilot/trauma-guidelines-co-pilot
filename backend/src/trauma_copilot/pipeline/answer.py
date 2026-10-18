"""Answer questions using retrieved EAST guideline passages."""

import os
import re
from functools import lru_cache

from dotenv import load_dotenv
from portkey_ai import Portkey

from llama_cloud_retriever import LlamaCloudRetriever


FALLBACK = "No applicable recommendation was identified in the EAST guidelines."
MODEL = "@zotgpt-api-bedrock-mantle/google.gemma-4-26b-a4b"


@lru_cache(maxsize=1)
def _get_retriever() -> LlamaCloudRetriever:
    """Create the retriever when the first question arrives."""
    load_dotenv()
    return LlamaCloudRetriever()


@lru_cache(maxsize=1)
def _get_portkey_client() -> Portkey:
    """Create the Portkey client when the first question arrives."""
    load_dotenv()
    return Portkey(api_key=os.environ.get("PORTKEY_API_KEY"))


def answer_question(question: str) -> dict:
    """Return an answer and only the guideline passages it cites."""
    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    retrieved_data = _get_retriever().retrieve(query=question, k=5)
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
    response = _get_portkey_client().chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": system_message},
            {"role": "user", "content": question},
        ],
        temperature=0,
    )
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
    return {
        "question": question,
        "found": found,
        "answer": answer_text,
        "citations": citations if found else [],
    }
