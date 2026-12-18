"""PDF validation, safe text extraction with PyMuPDF, and untrusted text sanitization."""
import re
from typing import Tuple
import fitz  # PyMuPDF


PDF_MAGIC_HEADER = b"%PDF-"

INJECTION_PATTERNS = [
    r"(?i)ignore\s+(all\s+)?previous\s+instructions",
    r"(?i)system\s*:\s*you\s+are",
    r"(?i)forget\s+your\s+rules",
    r"(?i)<\s*/?\s*system\s*>",
]


def sanitize_untrusted_text(text: str, max_chars: int = 18000) -> str:
    """Neutralize prompt-injection patterns and normalize whitespace from external PDFs or JDs."""
    if not text:
        return ""
    cleaned = text.replace("\x00", " ")
    for pat in INJECTION_PATTERNS:
        cleaned = re.sub(pat, "[filtered-phrase]", cleaned)
    cleaned = re.sub(r"[ \t]+", " ", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()[:max_chars]


def validate_and_extract_pdf(file_bytes: bytes, filename: str, max_size_mb: int = 5) -> Tuple[str, int]:
    """
    Validate extension, size, magic header, and extract text safely via PyMuPDF.
    Returns (extracted_text, page_count). Raises ValueError on invalid/unsafe/scanned PDFs.
    """
    if not filename or not filename.lower().endswith(".pdf"):
        raise ValueError("Only .pdf files are supported.")

    max_bytes = max_size_mb * 1024 * 1024
    if len(file_bytes) == 0:
        raise ValueError("Uploaded file is empty.")
    if len(file_bytes) > max_bytes:
        raise ValueError(f"File exceeds maximum allowed size of {max_size_mb} MB.")

    if not file_bytes[:1024].lstrip().startswith(PDF_MAGIC_HEADER):
        raise ValueError("Invalid PDF signature. File must start with %PDF-.")

    try:
        doc = fitz.open(stream=file_bytes, filetype="pdf")
    except Exception as exc:
        raise ValueError(f"Unable to open PDF document: {exc}") from exc

    try:
        if doc.is_encrypted:
            raise ValueError("Encrypted or password-protected PDFs are not supported.")
        if doc.page_count == 0 or doc.page_count > 15:
            raise ValueError("Resume PDF must contain between 1 and 15 pages.")

        pages_text = []
        for page in doc:
            pages_text.append(page.get_text("text"))
        raw_text = "\n".join(pages_text).strip()
    finally:
        doc.close()

    if len(raw_text) < 40:
        raise ValueError(
            "Could not extract sufficient text from this PDF. "
            "Please upload a text-based PDF (not a scanned image)."
        )

    return sanitize_untrusted_text(raw_text), len(pages_text)
