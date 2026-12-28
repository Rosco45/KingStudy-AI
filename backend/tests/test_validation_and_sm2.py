"""Tests for SM-2 spaced repetition algorithm and JSON validation/repair."""

import json
import pytest
from app.db.models import Flashcard, FlashcardDeck
from app.providers.base import AIProvider, AIProviderError
from app.schemas.schemas import AIQCMResponse
from app.services.ai_generation import _repair_json_text, generate_validated_json
from app.services.spaced_repetition import apply_sm2_review


def test_sm2_progression_and_reset(test_client):
    _, SessionLocal = test_client
    with SessionLocal() as db:
        deck = FlashcardDeck(title="Test Deck")
        db.add(deck)
        db.commit()
        db.refresh(deck)

        card = Flashcard(deck_id=deck.id, front="Q1", back="A1")
        db.add(card)
        db.commit()
        db.refresh(card)

        # First good review -> interval 1
        card = apply_sm2_review(db, card, 4)
        assert card.interval_days == 1
        assert card.repetitions == 1

        # Second good review -> interval 6, mastered True
        card = apply_sm2_review(db, card, 5)
        assert card.interval_days == 6
        assert card.repetitions == 2
        assert card.mastered is True

        # Failed review -> resets repetitions & mastered
        card = apply_sm2_review(db, card, 1)
        assert card.repetitions == 0
        assert card.interval_days == 1
        assert card.mastered is False


def test_json_repair_strips_fences_and_trailing_commas():
    dirty = '```json\n{"questions": [{"question": "Quelle est la réponse ?", "options": [{"text": "A", "is_correct": true}, {"text": "B", "is_correct": false}, {"text": "C", "is_correct": false},], "explanation": "Explication détaillée", "source_page": 1,}],}\n```'
    repaired = _repair_json_text(dirty)
    parsed = json.loads(repaired)
    validated = AIQCMResponse.model_validate(parsed)
    assert len(validated.questions) == 1


class _FlakyProvider(AIProvider):
    name = "mock"

    def __init__(self, responses: list[str]):
        self.responses = responses
        self.calls = 0

    async def get_status(self):
        pass

    async def list_models(self):
        return ["mock-model"]

    async def generate(self, prompt, system_prompt="", json_mode=False, temperature=0.2, max_tokens=2048, cancel_event=None):
        resp = self.responses[min(self.calls, len(self.responses) - 1)]
        self.calls += 1
        return resp

    async def embed(self, texts):
        return []


@pytest.mark.asyncio
async def test_generate_validated_json_retries_on_invalid():
    valid_json = json.dumps({
        "questions": [{
            "question": "Quelle est la capitale de la France ?",
            "options": [
                {"text": "Paris", "is_correct": True, "justification": "Capitale"},
                {"text": "Lyon", "is_correct": False, "justification": "Faux"},
                {"text": "Marseille", "is_correct": False, "justification": "Faux"},
            ],
            "explanation": "Paris est la capitale.",
            "source_page": 1,
            "topic": "Géographie",
        }]
    })
    provider = _FlakyProvider(["NOT JSON AT ALL", valid_json])
    res = await generate_validated_json(provider, "test", AIQCMResponse, max_retries=2)
    assert provider.calls == 2
    assert res.questions[0].options[0].text == "Paris"


@pytest.mark.asyncio
async def test_generate_validated_json_raises_when_all_retries_fail():
    provider = _FlakyProvider(["bad", "still bad", "nope"])
    with pytest.raises(AIProviderError):
        await generate_validated_json(provider, "test", AIQCMResponse, max_retries=2)
