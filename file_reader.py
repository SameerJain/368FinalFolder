"""Turn pasted text or an uploaded .txt, .pdf or .docx file into plain text."""

from pathlib import Path

# pypdf and python-docx are optional so .txt uploads still work without them.
try:
    from pypdf import PdfReader
except ImportError:
    PdfReader = None

try:
    import docx
except ImportError:
    docx = None

# About 3,000 tokens per document, so resume + job post fit in the model's context.
MAX_CHARS = 12000


def read_uploaded_file(upload):
    """Return the text of an uploaded file, or "" if no file was chosen.

    Raises ValueError with a message for the user if the file can't be read.
    """
    if upload is None or not upload.filename:
        return ""

    name = upload.filename
    ext = Path(name).suffix.lower()

    if ext == ".txt":
        text = upload.read().decode("utf-8-sig", errors="replace")
    elif ext == ".pdf":
        if PdfReader is None:
            raise ValueError("PDF uploads need pypdf. Run: pip install -r requirements.txt")
        try:
            text = "\n".join(page.extract_text() or "" for page in PdfReader(upload).pages)
        except Exception:
            raise ValueError(f"Could not read {name}. It may be damaged or password protected.")
    elif ext == ".docx":
        if docx is None:
            raise ValueError("Word uploads need python-docx. Run: pip install -r requirements.txt")
        try:
            document = docx.Document(upload)
        except Exception:
            raise ValueError(f"Could not read {name}. It may be damaged.")
        parts = [p.text for p in document.paragraphs]
        # Many resume templates lay things out in tables, which paragraphs skip.
        for table in document.tables:
            for row in table.rows:
                parts.extend(cell.text for cell in row.cells)
        text = "\n".join(parts)
    else:
        raise ValueError(f"{name} is not a .txt, .pdf or .docx file.")

    text = text.strip()
    if not text:
        raise ValueError(f"No text found in {name}. If it's a scanned PDF, paste the text instead.")
    return text


def pick_text(pasted_text, upload):
    """Use the uploaded file if there is one, otherwise the pasted text."""
    return read_uploaded_file(upload) or pasted_text.strip()


def clip_text(text):
    """Cut text to MAX_CHARS and say whether anything was removed.

    The text is left clean so it can be shown back to the user unchanged;
    the caller decides how to warn that the end was dropped.
    """
    if len(text) > MAX_CHARS:
        return text[:MAX_CHARS], True
    return text, False
