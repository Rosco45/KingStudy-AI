"""Integration tests for mocked AI generation (QCM, Flashcards, Summary, Chat RAG) and Backup."""

import json
from unittest.mock import patch
import fitz

from app.providers.base import AIProvider


class MockAIProvider(AIProvider):
    name = "mock"

    async def get_status(self):
        pass

    async def list_models(self):
        return ["qwen3:4b"]

    async def generate(self, prompt, system_prompt="", json_mode=False, temperature=0.2, max_tokens=2048, cancel_event=None):
        if "QCM" in prompt:
            return json.dumps({
                "questions": [{
                    "question": "Quel protocole garantit une livraison fiable ?",
                    "options": [
                        {"text": "TCP", "is_correct": True, "justification": "Mentionné p.1"},
                        {"text": "UDP", "is_correct": False, "justification": "Sans connexion"},
                        {"text": "ICMP", "is_correct": False, "justification": "Contrôle"},
                    ],
                    "explanation": "TCP assure la fiabilité.",
                    "source_page": 1,
                    "topic": "TCP/IP",
                }]
            })
        if "flashcards" in prompt:
            return json.dumps({
                "flashcards": [
                    {"front": "Que signifie TCP ?", "back": "Transmission Control Protocol", "source_page": 1}
                ]
            })
        return "Résumé du cours : TCP garantit la livraison fiable des données (p. 1)."

    async def embed(self, texts):
        return []


def _upload_and_analyze_pdf(client) -> int:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Le protocole TCP (Transmission Control Protocol) assure un transport fiable.")
    pdf_bytes = doc.tobytes()
    doc.close()

    resp = client.post(
        "/api/documents/upload",
        files=[("files", ("tcp.pdf", pdf_bytes, "application/pdf"))],
        data={"auto_analyze": "false"},
    )
    doc_id = resp.json()[0]["id"]
    client.post(f"/api/documents/{doc_id}/analyze")
    return doc_id


def test_qcm_flashcards_summary_chat_and_backup(test_client):
    client, _ = test_client
    doc_id = _upload_and_analyze_pdf(client)
    mock_prov = MockAIProvider()

    with (
        patch("app.api.quizzes.get_provider_from_settings", return_value=mock_prov),
        patch("app.api.flashcards.get_provider_from_settings", return_value=mock_prov),
        patch("app.api.summaries.get_provider_from_settings", return_value=mock_prov),
        patch("app.api.chat.get_provider_from_settings", return_value=mock_prov),
    ):
        # 1. Generate & submit QCM
        q_resp = client.post("/api/quizzes/generate", json={"document_id": doc_id, "quiz_type": "qcm", "count": 1})
        assert q_resp.status_code == 200
        quiz = q_resp.json()
        q_id = quiz["questions"][0]["id"]
        correct_ans_id = [a["id"] for a in quiz["questions"][0]["answers"] if a["is_correct"]][0]

        sub_resp = client.post(
            f"/api/quizzes/{quiz['id']}/submit",
            json={"answers": [{"question_id": q_id, "selected_answer_ids": [correct_ans_id]}], "elapsed_seconds": 15},
        )
        assert sub_resp.status_code == 200
        assert sub_resp.json()["score_on_20"] == 20.0

        # 2. Generate Flashcards & export CSV
        f_resp = client.post("/api/flashcards/generate", json={"document_id": doc_id, "count": 1})
        assert f_resp.status_code == 200
        deck_id = f_resp.json()["id"]
        exp_csv = client.get(f"/api/flashcards/decks/{deck_id}/export?format=csv&anki=true")
        assert exp_csv.status_code == 200
        assert "TCP" in exp_csv.text

        # 3. Generate Summary & export PDF
        s_resp = client.post("/api/summaries/generate", json={"document_id": doc_id, "summary_type": "short"})
        assert s_resp.status_code == 200
        sum_id = s_resp.json()["id"]
        exp_pdf = client.get(f"/api/summaries/{sum_id}/export?format=pdf")
        assert exp_pdf.status_code == 200
        assert exp_pdf.content.startswith(b"%PDF")

        # 4. RAG Chat
        c_resp = client.post("/api/chat", json={"document_ids": [doc_id], "message": "Explique TCP"})
        assert c_resp.status_code == 200
        assert len(c_resp.json()["citations"]) >= 1

    # 5. Backup ZIP
    b_resp = client.post("/api/backup")
    assert b_resp.status_code == 200
    assert b_resp.headers["content-type"] == "application/zip"
