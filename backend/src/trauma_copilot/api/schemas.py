"""Request and response models for the API."""

from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    question: str = Field(min_length=1)


class Citation(BaseModel):
    n: int
    doc_title: str
    page_number: int
    pdf_url: str | None = None
    image_url: str | None = None


class Review(BaseModel):
    supported: bool
    reason: str


class Answer(BaseModel):
    question: str
    found: bool
    answer: str
    citations: list[Citation]
    review: Review | None = None
