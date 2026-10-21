"""Question answering endpoint."""

from fastapi import APIRouter, HTTPException

from trauma_copilot.api.schemas import Answer, AskRequest
from trauma_copilot.pipeline.answer import answer_question


router = APIRouter(tags=["ask"])


@router.post("/api/ask", response_model=Answer)
def ask(request: AskRequest) -> Answer:
    """Answer a question using the guideline pipeline."""
    if not request.question.strip():
        raise HTTPException(status_code=422, detail="Question cannot be empty.")

    try:
        return Answer(**answer_question(request.question))
    except Exception as exc:
        raise HTTPException(status_code=502, detail="Unable to answer the question.") from exc
