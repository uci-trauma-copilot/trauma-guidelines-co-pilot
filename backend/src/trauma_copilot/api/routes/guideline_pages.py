"""Serve one page of a guideline PDF as an image, so a source card can show the cited page."""

from functools import lru_cache
from io import BytesIO
from threading import Lock

import pypdfium2 as pdfium
from fastapi import APIRouter, HTTPException, Response

from trauma_copilot.pipeline import answer as pipeline


router = APIRouter(tags=["guideline pages"])

# PDF pages are 72 points per inch, so 1.5 renders at 108 dpi: sharp on a source card.
PAGE_IMAGE_SCALE = 1.5
# pdfium can't render from two threads at once, and FastAPI runs sync routes on a thread pool.
_render_lock = Lock()


@router.get("/api/guideline-pages/{file_name}/{page_number}")
def guideline_page(file_name: str, page_number: int) -> Response:
    """Return page page_number (1 is the first page) of a guideline PDF as an image."""
    pdf_dir = pipeline.GUIDELINE_PDF_DIR.resolve()
    pdf_path = (pdf_dir / file_name).resolve()
    # Only plain file names inside the guideline folder, so no path can reach other files.
    if pdf_path.parent != pdf_dir or pdf_path.suffix.lower() != ".pdf" or not pdf_path.is_file():
        raise HTTPException(status_code=404, detail="Guideline not found.")

    image = _render_page(str(pdf_path), page_number)
    if image is None:
        raise HTTPException(status_code=404, detail="Page not found.")
    return Response(image, media_type="image/webp", headers={"Cache-Control": "public, max-age=86400"})


@lru_cache(maxsize=128)
def _render_page(pdf_path: str, page_number: int) -> bytes | None:
    """Render a page once and keep it, or return None if the PDF has no such page."""
    with _render_lock:
        pdf = pdfium.PdfDocument(pdf_path)
        try:
            if not 1 <= page_number <= len(pdf):
                return None
            image = pdf[page_number - 1].render(scale=PAGE_IMAGE_SCALE).to_pil()
            buffer = BytesIO()
            # WebP keeps the colour at about a third of the size of a PNG.
            image.save(buffer, format="WEBP", quality=80)
            return buffer.getvalue()
        finally:
            pdf.close()
