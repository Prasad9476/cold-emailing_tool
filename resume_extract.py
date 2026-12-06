"""Text extraction for PDF, DOCX and TXT resumes.

Uses free libraries only:
  - PyMuPDF (pymupdf) for PDF
  - python-docx for DOCX
  - Python standard library for TXT

The web app calls this through server.py, but the module is also usable
directly from tests or a shell:

    python resume_extract.py path/to/resume.pdf
"""

from __future__ import annotations

import io
import json
import os
import sys
import zipfile

MAX_BYTES = 8 * 1024 * 1024

PDF_MAGIC = b"%PDF-"
ZIP_MAGIC = b"PK\x03\x04"


class ExtractError(ValueError):
    """Raised when a file cannot be read or is not a supported resume."""


def _ext(filename: str) -> str:
    return os.path.splitext(filename or "")[1].lower()


def detect_format(data: bytes, filename: str = "") -> str:
    """Return 'pdf', 'docx' or 'txt', validating extension and magic bytes."""
    if not data:
        raise ExtractError("The file is empty.")
    if len(data) > MAX_BYTES:
        raise ExtractError("The file is larger than 8 MB.")

    ext = _ext(filename)
    is_pdf = data.startswith(PDF_MAGIC)
    is_zip = data.startswith(ZIP_MAGIC)

    if ext == ".pdf":
        if not is_pdf:
            raise ExtractError("This file has a .pdf extension but is not a valid PDF.")
        return "pdf"
    if ext == ".docx":
        if not is_zip:
            raise ExtractError("This file has a .docx extension but is not a valid DOCX.")
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as zf:
                if "word/document.xml" not in zf.namelist():
                    raise ExtractError("This DOCX file does not contain a Word document.")
        except zipfile.BadZipFile as exc:
            raise ExtractError("This DOCX file is corrupted.") from exc
        return "docx"
    if ext in (".txt", ".text", ".md"):
        if is_pdf or is_zip or b"\x00" in data[:4096]:
            raise ExtractError("This file is not plain text. Upload a PDF, DOCX or TXT resume.")
        return "txt"

    if ext:
        raise ExtractError("Unsupported file type. Upload a PDF, DOCX or TXT resume.")
    # A missing extension is accepted only when the content signature is
    # unambiguous; the HTTP endpoint still requires an approved extension.
    if is_pdf:
        return "pdf"
    if is_zip:
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            if "word/document.xml" in zf.namelist():
                return "docx"
    if b"\x00" not in data[:4096]:
        return "txt"
    raise ExtractError("Unsupported file type. Upload a PDF, DOCX or TXT resume.")


def _pdf_text(data: bytes) -> tuple[str, int]:
    try:
        import pymupdf  # type: ignore
    except ImportError:  # pragma: no cover - fallback for older PyMuPDF
        try:
            import fitz as pymupdf  # type: ignore
        except ImportError as exc:
            raise ExtractError("PDF support is not installed. Run: pip install PyMuPDF") from exc

    try:
        doc = pymupdf.open(stream=data, filetype="pdf")
    except Exception as exc:
        raise ExtractError("The PDF could not be opened. It may be corrupted or encrypted.") from exc

    try:
        if getattr(doc, "needs_pass", False):
            raise ExtractError("This PDF is password-protected. Upload an unlocked copy.")
        pages = []
        for page in doc:
            pages.append(page.get_text("text") or "")
        return "\n\n".join(pages).strip(), len(pages)
    finally:
        doc.close()


def _docx_text(data: bytes) -> tuple[str, int]:
    try:
        import docx  # type: ignore
    except ImportError as exc:
        raise ExtractError("DOCX support is not installed. Run: pip install python-docx") from exc

    try:
        document = docx.Document(io.BytesIO(data))
    except Exception as exc:
        raise ExtractError("The DOCX file could not be opened. It may be corrupted.") from exc

    lines: list[str] = []
    for paragraph in document.paragraphs:
        text = (paragraph.text or "").strip()
        if text:
            lines.append(text)
    for table in document.tables:
        for row in table.rows:
            cells = [(cell.text or "").strip() for cell in row.cells]
            if any(cells):
                lines.append(" | ".join(cells))
    return "\n".join(lines).strip(), 1


def _txt_text(data: bytes) -> tuple[str, int]:
    for encoding in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            text = data.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    else:  # pragma: no cover - latin-1 always decodes
        raise ExtractError("The text file could not be decoded.")
    return text.replace("\r\n", "\n").replace("\r", "\n").strip(), 1


def extract_text(data: bytes, filename: str = "") -> dict:
    """Extract plain text and metadata from a resume file."""
    fmt = detect_format(data, filename)
    if fmt == "pdf":
        text, pages = _pdf_text(data)
    elif fmt == "docx":
        text, pages = _docx_text(data)
    else:
        text, pages = _txt_text(data)

    if not text.strip():
        raise ExtractError(
            "No selectable text was found. This may be a scanned document; "
            "upload a text-based PDF/DOCX or paste the resume text."
        )
    return {"format": fmt, "pages": pages, "chars": len(text), "text": text}


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: python resume_extract.py <resume.pdf|resume.docx|resume.txt>", file=sys.stderr)
        return 2
    path = argv[1]
    try:
        with open(path, "rb") as fh:
            result = extract_text(fh.read(), path)
    except (OSError, ExtractError) as exc:
        print("ERROR: " + str(exc), file=sys.stderr)
        return 1
    print(json.dumps({k: v for k, v in result.items() if k != "text"}, indent=2))
    print("\n" + result["text"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
