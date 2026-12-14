from io import BytesIO

from pypdf import PdfReader

MAX_BYTES = 5 * 1024 * 1024


def pdf_to_text(data: bytes) -> str:
    if len(data) > MAX_BYTES:
        raise ValueError("File is larger than 5 MB.")
    if not data.startswith(b"%PDF"):
        raise ValueError("File is not a PDF.")
    try:
        reader = PdfReader(BytesIO(data))
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
    except Exception as exc:
        raise ValueError("Could not read this PDF.") from exc
    if not text.strip():
        raise ValueError("No text found. Scanned PDFs are not supported yet.")
    return text
