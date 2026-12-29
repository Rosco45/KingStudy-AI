"""Pydantic v2 schemas for API requests/responses and AI JSON output validation."""

from datetime import datetime
from typing import Any, Literal, Optional
from pydantic import BaseModel, Field, field_validator


# --- Settings ---
class SettingOut(BaseModel):
    id: int
    theme: str
    language: str
    ai_provider: str
    ai_model: str
    ollama_url: str
    lmstudio_url: str
    llamacpp_model_path: str
    llamacpp_threads: int
    llamacpp_ctx_size: int
    llamacpp_gpu_layers: int
    embedding_model: str
    default_difficulty: str
    default_question_count: int
    ocr_enabled: bool
    ocr_languages: str
    remote_api_enabled: bool
    remote_api_url: str
    gemini_api_key: str = ""
    groq_api_key: str = ""

    model_config = {"from_attributes": True}


class SettingUpdate(BaseModel):
    theme: Optional[Literal["light", "dark"]] = None
    language: Optional[Literal["fr", "en"]] = None
    ai_provider: Optional[Literal["llamacpp", "ollama", "lmstudio", "gemini", "groq", "remote"]] = None
    ai_model: Optional[str] = None
    ollama_url: Optional[str] = None
    lmstudio_url: Optional[str] = None
    llamacpp_model_path: Optional[str] = None
    llamacpp_threads: Optional[int] = Field(default=None, ge=1, le=64)
    llamacpp_ctx_size: Optional[int] = Field(default=None, ge=512, le=32768)
    llamacpp_gpu_layers: Optional[int] = Field(default=None, ge=0, le=200)
    embedding_model: Optional[str] = None
    default_difficulty: Optional[Literal["facile", "moyen", "difficile"]] = None
    default_question_count: Optional[int] = Field(default=None, ge=1, le=50)
    ocr_enabled: Optional[bool] = None
    ocr_languages: Optional[str] = None
    remote_api_enabled: Optional[bool] = None
    remote_api_url: Optional[str] = None
    gemini_api_key: Optional[str] = None
    groq_api_key: Optional[str] = None


# --- Subjects & Folders ---
class SubjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str = ""
    color: str = "#6D5DFC"
    icon: str = "BookOpen"


class SubjectUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    description: Optional[str] = None
    color: Optional[str] = None
    icon: Optional[str] = None


class SubjectOut(BaseModel):
    id: int
    name: str
    description: str
    color: str
    icon: str
    created_at: datetime
    document_count: int = 0

    model_config = {"from_attributes": True}


class FolderCreate(BaseModel):
    subject_id: int
    parent_id: Optional[int] = None
    name: str = Field(min_length=1, max_length=120)
    chapter_number: Optional[int] = None


class FolderOut(BaseModel):
    id: int
    subject_id: int
    parent_id: Optional[int]
    name: str
    chapter_number: Optional[int]
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Documents ---
class DocumentOut(BaseModel):
    id: int
    filename: str
    original_filename: str
    file_type: str
    file_size: int
    page_count: int
    subject_id: Optional[int]
    folder_id: Optional[int]
    chapter_title: str
    analysis_status: str
    analysis_progress: int
    analysis_message: str
    ocr_used: bool
    ocr_quality_warning: str
    extracted_metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    analyzed_at: Optional[datetime]

    model_config = {"from_attributes": True}


class DocumentPageOut(BaseModel):
    id: int
    page_number: int
    text_content: str
    headings: list[str] = Field(default_factory=list)
    is_ocr: bool
    char_count: int
    ocr_confidence: Optional[float]


# --- Flashcards ---
class FlashcardGenerateRequest(BaseModel):
    document_id: int
    title: Optional[str] = None
    count: int = Field(default=10, ge=1, le=40)
    difficulty: Literal["facile", "moyen", "difficile"] = "moyen"
    chapter_filter: Optional[str] = None
    task_id: Optional[str] = None


class FlashcardCreate(BaseModel):
    deck_id: int
    front: str = Field(min_length=1)
    back: str = Field(min_length=1)
    source_page: Optional[int] = None
    difficulty: Literal["facile", "moyen", "difficile"] = "moyen"


class FlashcardUpdate(BaseModel):
    front: Optional[str] = None
    back: Optional[str] = None
    mastered: Optional[bool] = None
    difficulty: Optional[Literal["facile", "moyen", "difficile"]] = None


class FlashcardReviewRequest(BaseModel):
    quality: int = Field(ge=0, le=5)  # SM-2 quality 0..5


class FlashcardOut(BaseModel):
    id: int
    deck_id: int
    front: str
    back: str
    source_page: Optional[int]
    difficulty: str
    mastered: bool
    easiness_factor: float
    interval_days: int
    repetitions: int
    next_review_at: datetime
    last_reviewed_at: Optional[datetime]

    model_config = {"from_attributes": True}


class FlashcardDeckOut(BaseModel):
    id: int
    title: str
    description: str
    subject_id: Optional[int]
    document_id: Optional[int]
    created_at: datetime
    cards: list[FlashcardOut] = Field(default_factory=list)

    model_config = {"from_attributes": True}


# --- Quizzes (QCM, True/False, Open, Cloze) ---
class QuizGenerateRequest(BaseModel):
    document_id: int
    title: Optional[str] = None
    quiz_type: Literal["qcm", "true_false", "open", "cloze"] = "qcm"
    count: int = Field(default=8, ge=1, le=30)
    difficulty: Literal["facile", "moyen", "difficile"] = "moyen"
    multiple_correct: bool = False
    mode: Literal["training", "exam"] = "training"
    time_limit_minutes: Optional[int] = Field(default=None, ge=1, le=240)
    immediate_correction: bool = True
    shuffle_questions: bool = False
    shuffle_answers: bool = False
    chapter_filter: Optional[str] = None
    task_id: Optional[str] = None


class QuizAnswerSubmitItem(BaseModel):
    question_id: int
    selected_answer_ids: list[int] = Field(default_factory=list)
    text_response: str = ""


class QuizSubmitRequest(BaseModel):
    answers: list[QuizAnswerSubmitItem]
    elapsed_seconds: int = Field(default=0, ge=0)


class OpenAnswerEvalRequest(BaseModel):
    question_id: int
    user_answer: str = Field(min_length=1)


# --- Summaries ---
class SummaryGenerateRequest(BaseModel):
    document_id: int
    summary_type: Literal[
        "short",
        "detailed",
        "sheet",
        "definitions",
        "key_points",
        "exam_questions",
        "outline",
        "concepts",
    ] = "short"
    title: Optional[str] = None
    task_id: Optional[str] = None


# --- Mock Exams ---
class ExamCreateRequest(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    subject_ids: list[int] = Field(default_factory=list)
    document_ids: list[int] = Field(min_length=1)
    question_types: list[Literal["qcm", "true_false", "open", "cloze"]] = Field(default=["qcm"])
    question_count: int = Field(default=15, ge=2, le=50)
    difficulty: Literal["facile", "moyen", "difficile"] = "moyen"
    duration_minutes: int = Field(default=30, ge=5, le=240)
    total_points: float = Field(default=20.0, ge=5.0, le=100.0)
    task_id: Optional[str] = None


# --- Chat ---
class ChatRequest(BaseModel):
    conversation_id: Optional[int] = None
    document_ids: list[int] = Field(default_factory=list)
    message: str = Field(min_length=1, max_length=4000)
    task_id: Optional[str] = None


# ============================================================
# Strict Pydantic Schemas for AI JSON Output Validation
# ============================================================

class AIQCMOption(BaseModel):
    text: str = Field(min_length=1)
    is_correct: bool
    justification: str = ""


class AIQCMQuestion(BaseModel):
    question: str = Field(min_length=5)
    options: list[AIQCMOption] = Field(min_length=3, max_length=5)
    explanation: str = Field(min_length=3)
    source_page: int = Field(ge=1)
    topic: str = "Général"

    @field_validator("options")
    @classmethod
    def check_at_least_one_correct(cls, v: list[AIQCMOption]) -> list[AIQCMOption]:
        if not any(opt.is_correct for opt in v):
            raise ValueError("Chaque QCM doit comporter au moins une bonne réponse.")
        if all(opt.is_correct for opt in v):
            raise ValueError("Toutes les options ne peuvent pas être correctes.")
        return v


class AIQCMResponse(BaseModel):
    questions: list[AIQCMQuestion] = Field(min_length=1)


class AIFlashcardItem(BaseModel):
    front: str = Field(min_length=2)
    back: str = Field(min_length=2)
    source_page: int = Field(ge=1)


class AIFlashcardResponse(BaseModel):
    flashcards: list[AIFlashcardItem] = Field(min_length=1)


class AITrueFalseItem(BaseModel):
    statement: str = Field(min_length=5)
    is_true: bool
    explanation: str = Field(min_length=3)
    source_page: int = Field(ge=1)
    topic: str = "Général"


class AITrueFalseResponse(BaseModel):
    questions: list[AITrueFalseItem] = Field(min_length=1)


class AIClozeItem(BaseModel):
    sentence_with_blank: str = Field(min_length=5)
    missing_word: str = Field(min_length=1)
    explanation: str = ""
    source_page: int = Field(ge=1)
    topic: str = "Général"

    @field_validator("sentence_with_blank")
    @classmethod
    def must_contain_blank(cls, v: str) -> str:
        if "___" not in v and "[...]" not in v:
            raise ValueError("Le texte à trous doit contenir '___'.")
        return v


class AIClozeResponse(BaseModel):
    questions: list[AIClozeItem] = Field(min_length=1)


class AIOpenQuestionItem(BaseModel):
    question: str = Field(min_length=5)
    reference_answer: str = Field(min_length=5)
    explanation: str = ""
    source_page: int = Field(ge=1)
    topic: str = "Général"


class AIOpenQuestionResponse(BaseModel):
    questions: list[AIOpenQuestionItem] = Field(min_length=1)


class AIOpenEvaluationResponse(BaseModel):
    appreciation: str
    correct_points: list[str] = Field(default_factory=list)
    missing_points: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
    suggested_answer: str
    indicative_score_on_20: float = Field(ge=0, le=20)
    ai_disclaimer: str = "Évaluation générée par l'IA locale à titre indicatif ; une vérification reste recommandée."
