"""SQLAlchemy ORM models for KingStudy AI local SQLite database."""

from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.db.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Subject(Base):
    __tablename__ = "subjects"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False, unique=True)
    description = Column(Text, default="")
    color = Column(String(32), default="#6D5DFC")
    icon = Column(String(64), default="BookOpen")
    created_at = Column(DateTime(timezone=True), default=utcnow)

    folders = relationship("Folder", back_populates="subject", cascade="all, delete-orphan")
    documents = relationship("Document", back_populates="subject")
    flashcard_decks = relationship("FlashcardDeck", back_populates="subject")
    quizzes = relationship("Quiz", back_populates="subject")
    summaries = relationship("Summary", back_populates="subject")


class Folder(Base):
    __tablename__ = "folders"

    id = Column(Integer, primary_key=True, index=True)
    subject_id = Column(Integer, ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False)
    parent_id = Column(Integer, ForeignKey("folders.id", ondelete="CASCADE"), nullable=True)
    name = Column(String(120), nullable=False)
    chapter_number = Column(Integer, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    subject = relationship("Subject", back_populates="folders")
    documents = relationship("Document", back_populates="folder")


class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String(255), nullable=False)
    original_filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_type = Column(String(16), nullable=False)  # pdf, docx, txt
    file_size = Column(Integer, nullable=False)  # bytes
    page_count = Column(Integer, default=0)
    subject_id = Column(Integer, ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True)
    folder_id = Column(Integer, ForeignKey("folders.id", ondelete="SET NULL"), nullable=True)
    chapter_title = Column(String(255), default="")
    analysis_status = Column(String(32), default="pending")  # pending, processing, completed, failed
    analysis_progress = Column(Integer, default=0)  # 0-100
    analysis_message = Column(Text, default="")
    ocr_used = Column(Boolean, default=False)
    ocr_quality_warning = Column(Text, default="")
    content_hash = Column(String(64), default="", index=True)
    extracted_metadata_json = Column(Text, default="{}")  # headings, definitions, concepts, formulas, dates
    created_at = Column(DateTime(timezone=True), default=utcnow)
    analyzed_at = Column(DateTime(timezone=True), nullable=True)

    subject = relationship("Subject", back_populates="documents")
    folder = relationship("Folder", back_populates="documents")
    pages = relationship("DocumentPage", back_populates="document", cascade="all, delete-orphan")
    chunks = relationship("DocumentChunk", back_populates="document", cascade="all, delete-orphan")
    flashcard_decks = relationship("FlashcardDeck", back_populates="document")
    quizzes = relationship("Quiz", back_populates="document")
    summaries = relationship("Summary", back_populates="document")


class DocumentPage(Base):
    __tablename__ = "document_pages"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    page_number = Column(Integer, nullable=False)
    text_content = Column(Text, default="")
    headings_json = Column(Text, default="[]")
    is_ocr = Column(Boolean, default=False)
    char_count = Column(Integer, default=0)
    ocr_confidence = Column(Float, nullable=True)

    document = relationship("Document", back_populates="pages")


class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    chunk_index = Column(Integer, nullable=False)
    page_number = Column(Integer, nullable=False)
    chapter_title = Column(String(255), default="")
    content = Column(Text, nullable=False)
    embedding_json = Column(Text, default="[]")
    token_estimate = Column(Integer, default=0)

    document = relationship("Document", back_populates="chunks")


class FlashcardDeck(Base):
    __tablename__ = "flashcard_decks"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, default="")
    subject_id = Column(Integer, ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True)
    document_id = Column(Integer, ForeignKey("documents.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    subject = relationship("Subject", back_populates="flashcard_decks")
    document = relationship("Document", back_populates="flashcard_decks")
    cards = relationship("Flashcard", back_populates="deck", cascade="all, delete-orphan")


class Flashcard(Base):
    __tablename__ = "flashcards"

    id = Column(Integer, primary_key=True, index=True)
    deck_id = Column(Integer, ForeignKey("flashcard_decks.id", ondelete="CASCADE"), nullable=False, index=True)
    front = Column(Text, nullable=False)
    back = Column(Text, nullable=False)
    source_page = Column(Integer, nullable=True)
    difficulty = Column(String(32), default="moyen")
    mastered = Column(Boolean, default=False)
    # SM-2 Spaced Repetition fields
    easiness_factor = Column(Float, default=2.5)
    interval_days = Column(Integer, default=0)
    repetitions = Column(Integer, default=0)
    next_review_at = Column(DateTime(timezone=True), default=utcnow)
    last_reviewed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    deck = relationship("FlashcardDeck", back_populates="cards")


class Quiz(Base):
    __tablename__ = "quizzes"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    quiz_type = Column(String(32), default="qcm")  # qcm, true_false, open, cloze, mixed
    difficulty = Column(String(32), default="moyen")
    mode = Column(String(32), default="training")  # training, exam
    time_limit_minutes = Column(Integer, nullable=True)
    immediate_correction = Column(Boolean, default=True)
    shuffle_questions = Column(Boolean, default=False)
    shuffle_answers = Column(Boolean, default=False)
    subject_id = Column(Integer, ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True)
    document_id = Column(Integer, ForeignKey("documents.id", ondelete="SET NULL"), nullable=True)
    disclaimer_domain = Column(String(64), default="")  # medical, scientific, legal, or empty
    created_at = Column(DateTime(timezone=True), default=utcnow)

    subject = relationship("Subject", back_populates="quizzes")
    document = relationship("Document", back_populates="quizzes")
    questions = relationship("QuizQuestion", back_populates="quiz", cascade="all, delete-orphan")
    attempts = relationship("QuizAttempt", back_populates="quiz", cascade="all, delete-orphan")


class QuizQuestion(Base):
    __tablename__ = "quiz_questions"

    id = Column(Integer, primary_key=True, index=True)
    quiz_id = Column(Integer, ForeignKey("quizzes.id", ondelete="CASCADE"), nullable=False, index=True)
    question_type = Column(String(32), default="qcm")  # qcm, true_false, open, cloze
    question_text = Column(Text, nullable=False)
    explanation = Column(Text, default="")
    reference_answer = Column(Text, default="")  # for open / cloze
    source_page = Column(Integer, nullable=True)
    topic = Column(String(120), default="")
    multiple_correct = Column(Boolean, default=False)
    validated_by_user = Column(Boolean, default=False)
    order_index = Column(Integer, default=0)

    quiz = relationship("Quiz", back_populates="questions")
    answers = relationship("QuizAnswer", back_populates="question", cascade="all, delete-orphan")


class QuizAnswer(Base):
    __tablename__ = "quiz_answers"

    id = Column(Integer, primary_key=True, index=True)
    question_id = Column(Integer, ForeignKey("quiz_questions.id", ondelete="CASCADE"), nullable=False, index=True)
    answer_text = Column(Text, nullable=False)
    is_correct = Column(Boolean, default=False)
    justification = Column(Text, default="")

    question = relationship("QuizQuestion", back_populates="answers")


class QuizAttempt(Base):
    __tablename__ = "quiz_attempts"

    id = Column(Integer, primary_key=True, index=True)
    quiz_id = Column(Integer, ForeignKey("quizzes.id", ondelete="CASCADE"), nullable=False, index=True)
    score_on_20 = Column(Float, default=0.0)
    percentage = Column(Float, default=0.0)
    correct_count = Column(Integer, default=0)
    wrong_count = Column(Integer, default=0)
    unanswered_count = Column(Integer, default=0)
    elapsed_seconds = Column(Integer, default=0)
    weak_topics_json = Column(Text, default="[]")
    completed_at = Column(DateTime(timezone=True), default=utcnow)

    quiz = relationship("Quiz", back_populates="attempts")
    attempt_answers = relationship("QuizAttemptAnswer", back_populates="attempt", cascade="all, delete-orphan")


class QuizAttemptAnswer(Base):
    __tablename__ = "quiz_attempt_answers"

    id = Column(Integer, primary_key=True, index=True)
    attempt_id = Column(Integer, ForeignKey("quiz_attempts.id", ondelete="CASCADE"), nullable=False, index=True)
    question_id = Column(Integer, ForeignKey("quiz_questions.id", ondelete="CASCADE"), nullable=False)
    selected_answer_ids_json = Column(Text, default="[]")
    text_response = Column(Text, default="")
    is_correct = Column(Boolean, default=False)
    ai_feedback_json = Column(Text, default="{}")


    attempt = relationship("QuizAttempt", back_populates="attempt_answers")


class Exam(Base):
    __tablename__ = "exams"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    subject_ids_json = Column(Text, default="[]")
    document_ids_json = Column(Text, default="[]")
    question_types_json = Column(Text, default='["qcm"]')
    difficulty = Column(String(32), default="moyen")
    total_points = Column(Float, default=20.0)
    duration_minutes = Column(Integer, default=30)
    quiz_id = Column(Integer, ForeignKey("quizzes.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class StudySession(Base):
    __tablename__ = "study_sessions"

    id = Column(Integer, primary_key=True, index=True)
    session_type = Column(String(32), nullable=False)  # flashcards, quiz, exam, reading, chat
    subject_id = Column(Integer, ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True)
    document_id = Column(Integer, ForeignKey("documents.id", ondelete="SET NULL"), nullable=True)
    duration_seconds = Column(Integer, default=0)
    score_percentage = Column(Float, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class ReviewHistory(Base):
    __tablename__ = "review_history"

    id = Column(Integer, primary_key=True, index=True)
    flashcard_id = Column(Integer, ForeignKey("flashcards.id", ondelete="CASCADE"), nullable=False, index=True)
    quality = Column(Integer, nullable=False)  # 0-5 SM-2 rating
    previous_interval = Column(Integer, default=0)
    new_interval = Column(Integer, default=0)
    reviewed_at = Column(DateTime(timezone=True), default=utcnow)


class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), default="Nouvelle discussion")
    document_ids_json = Column(Text, default="[]")
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan")


class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False, index=True)
    role = Column(String(16), nullable=False)  # user, assistant
    content = Column(Text, nullable=False)
    citations_json = Column(Text, default="[]")  # [{document_id, filename, page_number, excerpt}]
    created_at = Column(DateTime(timezone=True), default=utcnow)

    conversation = relationship("Conversation", back_populates="messages")


class Summary(Base):
    __tablename__ = "summaries"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    summary_type = Column(String(64), default="short")  # short, detailed, sheet, definitions, key_points, exam_questions, outline, concepts
    content_markdown = Column(Text, nullable=False)
    subject_id = Column(Integer, ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True)
    document_id = Column(Integer, ForeignKey("documents.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    subject = relationship("Subject", back_populates="summaries")
    document = relationship("Document", back_populates="summaries")


class Setting(Base):
    __tablename__ = "settings"

    id = Column(Integer, primary_key=True, default=1)
    theme = Column(String(16), default="light")  # light, dark
    language = Column(String(16), default="fr")  # fr, en
    ai_provider = Column(String(32), default="llamacpp")  # llamacpp, ollama, lmstudio, remote
    ai_model = Column(String(255), default="qwen3:4b")
    ollama_url = Column(String(255), default="http://127.0.0.1:11434")
    lmstudio_url = Column(String(255), default="http://127.0.0.1:1234/v1")
    llamacpp_model_path = Column(String(500), default="")
    llamacpp_threads = Column(Integer, default=4)
    llamacpp_ctx_size = Column(Integer, default=4096)
    llamacpp_gpu_layers = Column(Integer, default=0)
    embedding_model = Column(String(255), default="nomic-embed-text")
    default_difficulty = Column(String(32), default="moyen")
    default_question_count = Column(Integer, default=10)
    ocr_enabled = Column(Boolean, default=True)
    ocr_languages = Column(String(64), default="fra+eng")
    remote_api_enabled = Column(Boolean, default=False)
    remote_api_url = Column(String(255), default="")
    gemini_api_key = Column(String(255), default="")
    groq_api_key = Column(String(255), default="")
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
