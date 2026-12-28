"""Integration tests for PDF/TXT upload, security validation, PyMuPDF analysis, and deletion."""

import fitz


def _make_sample_pdf_bytes(text: str) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    data = doc.tobytes()
    doc.close()
    return data


def test_upload_analyze_and_delete_pdf(test_client):
    client, _ = test_client
    pdf_bytes = _make_sample_pdf_bytes(
        "Chapitre 1 : Réseaux Informatiques\n"
        "Définition : Le protocole TCP garantit une livraison fiable des paquets.\n"
        "Exemple : HTTP utilise TCP sur le port 80.\n"
        "Date : 1983."
    )

    resp = client.post(
        "/api/documents/upload",
        files=[("files", ("cours_reseaux.pdf", pdf_bytes, "application/pdf"))],
        data={"auto_analyze": "false"},
    )
    assert resp.status_code == 200
    doc_id = resp.json()[0]["id"]

    # Trigger synchronous analysis
    an_resp = client.post(f"/api/documents/{doc_id}/analyze")
    assert an_resp.status_code == 200
    data = an_resp.json()
    assert data["analysis_status"] == "completed"
    assert data["page_count"] == 1
    assert "definitions" in data["extracted_metadata"]

    # Check pages endpoint
    pages_resp = client.get(f"/api/documents/{doc_id}/pages")
    assert pages_resp.status_code == 200
    assert "TCP" in pages_resp.json()[0]["text_content"]

    # Check file preview endpoint
    file_resp = client.get(f"/api/documents/{doc_id}/file")
    assert file_resp.status_code == 200
    assert file_resp.headers["content-type"] == "application/pdf"

    # Delete document
    del_resp = client.delete(f"/api/documents/{doc_id}")
    assert del_resp.status_code == 200
    assert client.get(f"/api/documents/{doc_id}").status_code == 404


def test_reject_invalid_magic_bytes_pdf(test_client):
    client, _ = test_client
    fake_pdf = b"This is not a real PDF file"
    resp = client.post(
        "/api/documents/upload",
        files=[("files", ("malicious.pdf", fake_pdf, "application/pdf"))],
        data={"auto_analyze": "false"},
    )
    assert resp.status_code == 400
    assert "PDF valide" in resp.json()["detail"]
