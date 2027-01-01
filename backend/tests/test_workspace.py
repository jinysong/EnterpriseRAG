import os
from io import BytesIO
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from backend import main, providers, rag

client = TestClient(main.app)


def pdf_bytes(text=None):
    writer = PdfWriter()
    writer.add_blank_page(width=300, height=300)
    if text:
        page = writer.add_blank_page(width=300, height=300)
        font = DictionaryObject(
            {
                NameObject("/Type"): NameObject("/Font"),
                NameObject("/Subtype"): NameObject("/Type1"),
                NameObject("/BaseFont"): NameObject("/Helvetica"),
            }
        )
        page[NameObject("/Resources")] = DictionaryObject(
            {NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})}
        )
        stream = DecodedStreamObject()
        stream.set_data(f"BT /F1 12 Tf 20 200 Td ({text}) Tj ET".encode())
        page[NameObject("/Contents")] = stream
    buffer = BytesIO()
    writer.write(buffer)
    return buffer.getvalue()


def test_txt_hash_lines_and_pdf_page_numbers(monkeypatch):
    def capture(connect, name, text, **kwargs):
        return rag.parse(text, name)[1]

    monkeypatch.setattr(rag, "ingest", capture)
    text = "# ERROR E302 control plane unavailable\n# Retry count 3"
    for name, body, expected in [
        ("incident.txt", text, ["incident.txt", text]),
        (
            "example.pdf",
            pdf_bytes("# Orchid relay"),
            ["example.pdf > Page 2", "# Orchid relay"],
        ),
    ]:
        res = client.post("/documents/upload", files={"file": (name, body)})
        assert res.status_code == 200 and res.json() == [expected]


@pytest.mark.parametrize(
    "name,data,status",
    [
        ("empty.pdf", pdf_bytes(), 422),
        ("bad.pdf", b"broken", 422),
        ("large.txt", b"A" * (5 * 1024 * 1024 + 1), 413),
        ("wrong.txt", b"\xff\xfe", 422),
        ("bad.exe", b"test", 422),
    ],
)
def test_invalid_uploads(name, data, status):
    res = client.post("/documents/upload", files={"file": (name, data)})
    assert res.status_code == status
    assert res.headers["x-request-id"]


@pytest.mark.skipif(os.getenv("LIVE_DB") != "1", reason="requires pgvector")
def test_revision_conflict_and_saved_feedback(monkeypatch):
    monkeypatch.setenv("RAG_PROVIDER", "local")
    monkeypatch.setattr(
        providers, "embed", lambda texts, model: [[1.0] + [0.0] * 1535 for _ in texts]
    )
    thread = str(uuid4())
    article = "case-" + thread + ".txt"
    first = client.post("/documents/upload", files={"file": (article, "# E302")}).json()
    path = "/documents/" + str(first["document_id"])
    try:
        answer = client.post(
            "/chat", json={"question": "E302", "conversation_id": thread}
        )
        rid = answer.headers["x-request-id"]
        assert answer.json()["request_id"] == rid
        assert answer.json()["sources"][0]["source"] == article
        assert client.put("/feedback/" + rid, json={"feedback": "incorrect"}).is_success
        assert client.post(path + "/reindex?revision=1").json()["revision"] == 2
        assert client.delete(path + "?revision=1").status_code == 409
        turns = client.get("/conversations/" + thread).json()
        assert turns[0]["feedback"] == "incorrect"
        assert turns[0]["sources"][0]["archived"]
        assert client.delete(path + "?revision=2").is_success
    finally:
        client.delete("/conversations/" + thread)
        with main.connect() as db:
            db.execute(
                "DELETE FROM documents WHERE source_path=%s AND tenant='local'",
                (article,),
            )
