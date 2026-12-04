"""Read text out of an uploaded resume or job file.

Role 1 helper. The form lets users either paste text or upload a
.txt, .pdf, or .docx file. This file turns any of those into plain text.

Only standard, easy-to-read code on purpose so anyone on the team
can follow it.
"""

# HOW THIS FILE WORKS (study guide):
# The browser sends an uploaded file as a FileStorage object (has .filename
# and .read()). We look at the filename ending to pick a reader:
# - .txt: bytes decoded straight to text. errors="replace" means weird
#   characters become a placeholder instead of crashing.
# - .pdf: pypdf opens it, we pull text page by page and join with newlines.
#   Scanned-image PDFs have no text inside, so they come back empty.
# - .docx: a .docx is really a zip of XML files; python-docx hides that and
#   gives us .paragraphs, which we join with newlines.
# Both imports are OPTIONAL (try/except at the top): if a teammate never
# installed pypdf, .txt still works and PDFs get a clear message.
# The try/except around parsing is a real bug fix: a corrupt upload used to
# crash the whole page (HTTP 500). Now it returns a "[Could not read...]"
# message that the template shows like normal text.
# pick_text: file wins if one was uploaded, otherwise use the textarea.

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
        try:
            reader = PdfReader(upload)
            pages = [page.extract_text() or "" for page in reader.pages]
        except Exception:
            # Corrupt or scanned-image PDFs cannot be read as text.
            # Return a message instead of crashing the request (no 500).
            return "[Could not read this PDF. It may be corrupt or scanned images. Try .txt instead.]"
        text = "\n".join(pages)

    elif name.endswith(".docx"):
        # Word document: join every paragraph.
        if docx is None:
            return "[DOCX support needs 'pip install python-docx']"
        try:
            document = docx.Document(upload)
        except Exception:
            return "[Could not read this .docx file. It may be corrupt. Try .txt instead.]"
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
