"""Question answering endpoints."""

import json
from collections.abc import Iterator
from queue import Queue
from threading import Thread

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from trauma_copilot.api.auth import require_session
from trauma_copilot.api.schemas import Answer, AskRequest
from trauma_copilot.pipeline.answer import answer_question


# Every ask route needs a signed-in session.
router = APIRouter(tags=["ask"], dependencies=[Depends(require_session)])


@router.post("/api/ask", response_model=Answer)
def ask(request: AskRequest) -> Answer:
    """Answer a question using the guideline pipeline."""
    if not request.question.strip():
        raise HTTPException(status_code=422, detail="Question cannot be empty.")

    try:
        return Answer(**answer_question(request.question))
    except Exception as exc:
        raise HTTPException(status_code=502, detail="Unable to answer the question.") from exc


@router.post("/api/ask/stream")
def ask_stream(request: AskRequest) -> StreamingResponse:
    """Stream each pipeline step as a JSON line, then the answer as the last line.

    The answer can't stream token by token, because the verifier has to see the
    whole answer before anyone does. Steps let a slow answer look alive instead.
    """
    if not request.question.strip():
        raise HTTPException(status_code=422, detail="Question cannot be empty.")

    return StreamingResponse(_stream_answer(request.question), media_type="application/x-ndjson")


def _stream_answer(question: str) -> Iterator[str]:
    lines: Queue = Queue()

    def run() -> None:
        try:
            result = answer_question(question, on_step=lambda name: lines.put({"step": name}))
            lines.put(Answer(**result).model_dump())
        except Exception:
            # Headers are already sent, so the error goes in the stream.
            lines.put({"error": "Unable to answer the question."})
        lines.put(None)

    Thread(target=run, daemon=True).start()
    while (line := lines.get()) is not None:
        yield json.dumps(line) + "\n"
