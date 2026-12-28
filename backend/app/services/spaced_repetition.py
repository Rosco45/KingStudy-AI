"""SM-2 Spaced Repetition algorithm and local review scheduling."""

from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session

from app.db.models import Flashcard, ReviewHistory


def apply_sm2_review(db: Session, card: Flashcard, quality: int) -> Flashcard:
    """
    Update flashcard scheduling using the SuperMemo SM-2 algorithm.
    quality: integer 0..5 (0=blackout, 3=hard pass, 4=good, 5=easy)
    """
    q = max(0, min(5, int(quality)))
    prev_interval = card.interval_days

    if q < 3:
        card.repetitions = 0
        card.interval_days = 1
        card.mastered = False
    else:
        if card.repetitions == 0:
            card.interval_days = 1
        elif card.repetitions == 1:
            card.interval_days = 6
        else:
            card.interval_days = max(1, round(card.interval_days * card.easiness_factor))
        card.repetitions += 1
        if q >= 4 and card.repetitions >= 2:
            card.mastered = True

    # Update easiness factor (minimum 1.3)
    ef = card.easiness_factor + (0.1 - (5 - q) * (0.08 + (5 - q) * 0.02))
    card.easiness_factor = round(max(1.3, ef), 2)

    now = datetime.now(timezone.utc)
    card.last_reviewed_at = now
    card.next_review_at = now + timedelta(days=card.interval_days)

    db.add(
        ReviewHistory(
            flashcard_id=card.id,
            quality=q,
            previous_interval=prev_interval,
            new_interval=card.interval_days,
            reviewed_at=now,
        )
    )
    db.commit()
    db.refresh(card)
    return card
