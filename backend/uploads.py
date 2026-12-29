"""Convert an uploaded file to the exact index input retained for reindexing."""

import re
from io import BytesIO

from fastapi import HTTPException, UploadFile
from pypdf import PdfReader

MAX_BYTES = 5 * 1024 * 1024


def extract(file: UploadFile):
    name = file.filename or ""
    if not re.fullmatch(r"[\w][\w. -]{0,119}\.(?:md|txt|pdf)", name, re.I):
        raise HTTPException(
            422, "Choose a Markdown, TXT or PDF file with a simple filename."
        )
    raw = file.file.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise HTTPException(413, "File exceeds 5 MiB.")
    if name.lower().endswith(".pdf"):
        try:
            pdf = PdfReader(BytesIO(raw))
            if pdf.is_encrypted or len(pdf.pages) > 100:
                raise HTTPException(422, "Use an unencrypted PDF of at most 100 pages.")
            sections = []
            size = 0
            for page in pdf.pages:
                body = (page.extract_text() or "").strip()
                size += len(body)
                if size > 50000:
                    raise HTTPException(422, "Split this PDF into shorter files.")
                sections.append(body.replace("\f", " "))
            text = "\f".join(sections)
            if not text.strip():
                raise HTTPException(
                    422, "No selectable text. Run OCR before uploading."
                )
        except HTTPException:
            raise
        except Exception as exc:
            raise HTTPException(422, "Could not read this PDF.") from exc
    else:
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise HTTPException(422, "Save the file as UTF-8.") from exc
    if not text.strip() or "\x00" in text or len(text) > 50000:
        raise HTTPException(422, "Use 1–50,000 characters of readable text.")
    return name, text
