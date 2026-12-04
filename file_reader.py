"""Read text out of an uploaded resume or job file.

Role 1 helper. The form lets users either paste text or upload a
.txt, .pdf, or .docx file. This file turns any of those into plain text.

Only standard, easy-to-read code on purpose so anyone on the team
can follow it.
"""

# pypdf and python-docx are optional. If a teammate does not have them
# installed, .txt uploads still work and we show a clear message.
try:
    from pypdf import PdfReader
except ImportError:  # pypdf not installed
    PdfReader = None

try:
    import docx
except ImportError:  # python-docx not installed
    docx = None


# Keep uploads small so a huge file cannot crash the app.
MAX_CHARS = 20000


def read_uploaded_file(upload):
    """Return the text inside an uploaded Flask file, or "" if none.

    `upload` is a Werkzeug FileStorage (or None when the user pasted
    text instead). We pick the reader based on the file extension.
    """
    if upload is None or not upload.filename:
        return ""

    name = upload.filename.lower()

    if name.endswith(".txt"):
        # Plain text: just decode it.
        text = upload.read().decode("utf-8", errors="replace")

    elif name.endswith(".pdf"):
        # PDF: read each page and join them with newlines.
        if PdfReader is None:
            return "[PDF support needs 'pip install pypdf']"
        reader = PdfReader(upload)
        pages = [page.extract_text() or "" for page in reader.pages]
        text = "\n".join(pages)

    elif name.endswith(".docx"):
        # Word document: join every paragraph.
        if docx is None:
            return "[DOCX support needs 'pip install python-docx']"
        document = docx.Document(upload)
        text = "\n".join(p.text for p in document.paragraphs)

    else:
        return "[Unsupported file type. Please upload .txt, .pdf, or .docx.]"

    # Cut very long files down to size and say so.
    text = text.strip()
    if len(text) > MAX_CHARS:
        text = text[:MAX_CHARS] + "\n\n[Note: file was cut to 20,000 characters.]"
    return text


def pick_text(pasted_text, upload):
    """Prefer the uploaded file, fall back to the pasted textarea text."""
    from_file = read_uploaded_file(upload)
    if from_file:
        return from_file
    return (pasted_text or "").strip()
