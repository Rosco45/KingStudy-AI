import axios from "axios";

export const API_BASE = import.meta.env.VITE_API_URL
  ? `${String(import.meta.env.VITE_API_URL).replace(/\/$/, "")}/api`
  : "/api";

export function getAccessToken(): string {
  return typeof sessionStorage !== "undefined" ? sessionStorage.getItem("ks_access_token") || "" : "";
}

export function setAccessToken(token: string): void {
  if (typeof sessionStorage !== "undefined") {
    if (token) sessionStorage.setItem("ks_access_token", token);
    else sessionStorage.removeItem("ks_access_token");
  }
}

export function apiUrl(path: string): string {
  const clean = path.startsWith("/") ? path : `/${path}`;
  const full = `${API_BASE}${clean}`;
  const token = getAccessToken();
  if (!token) return full;
  const sep = full.includes("?") ? "&" : "?";
  return `${full}${sep}token=${encodeURIComponent(token)}`;
}

export const api = axios.create({
  baseURL: API_BASE,
  timeout: 600000,
});

api.interceptors.request.use((config) => {
  const token = getAccessToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export interface ProviderStatus {
  provider: string;
  available: boolean;
  installed: boolean;
  running: boolean;
  active_model: string;
  models: string[];
  message: string;
  setup_instructions: string;
}

export interface HealthResponse {
  status: string;
  app: string;
  version: string;
  active_provider: string;
  ai_ready: boolean;
  tesseract_available: boolean;
  ocr_languages: string[];
  storage_bytes: number;
  providers: Record<string, ProviderStatus>;
}

export interface AppSettings {
  id: number;
  theme: "light" | "dark";
  language: "fr" | "en";
  ai_provider: "llamacpp" | "ollama" | "lmstudio" | "gemini" | "groq" | "remote";
  ai_model: string;
  ollama_url: string;
  lmstudio_url: string;
  llamacpp_model_path: string;
  llamacpp_threads: number;
  llamacpp_ctx_size: number;
  llamacpp_gpu_layers: number;
  embedding_model: string;
  default_difficulty: "facile" | "moyen" | "difficile";
  default_question_count: number;
  ocr_enabled: boolean;
  ocr_languages: string;
  remote_api_enabled: boolean;
  remote_api_url: string;
  gemini_api_key?: string;
  groq_api_key?: string;
}

export interface SubjectItem {
  id: number;
  name: string;
  description: string;
  color: string;
  icon: string;
  created_at: string;
  document_count: number;
}

export interface FolderItem {
  id: number;
  subject_id: number;
  parent_id: number | null;
  name: string;
  chapter_number: number | null;
}

export interface DocumentItem {
  id: number;
  filename: string;
  original_filename: string;
  file_type: string;
  file_size: number;
  page_count: number;
  subject_id: number | null;
  folder_id: number | null;
  chapter_title: string;
  analysis_status: "pending" | "processing" | "completed" | "failed";
  analysis_progress: number;
  analysis_message: string;
  ocr_used: boolean;
  ocr_quality_warning: string;
  extracted_metadata: {
    headings?: { page: number; title: string }[];
    definitions?: { page: number; text: string }[];
    formulas?: { page: number; text: string }[];
    dates?: string[];
    examples?: { page: number; text: string }[];
    key_concepts?: string[];
  };
  created_at: string;
  analyzed_at: string | null;
}

export interface FlashcardItem {
  id: number;
  deck_id: number;
  front: string;
  back: string;
  source_page: number | null;
  difficulty: string;
  mastered: boolean;
  easiness_factor: number;
  interval_days: number;
  repetitions: number;
  next_review_at: string;
}

export interface FlashcardDeckItem {
  id: number;
  title: string;
  description: string;
  subject_id: number | null;
  document_id: number | null;
  created_at: string;
  cards: FlashcardItem[];
}

export interface QuizAnswerOption {
  id: number;
  answer_text: string;
  is_correct: boolean;
  justification: string;
}

export interface QuizQuestionItem {
  id: number;
  question_type: "qcm" | "true_false" | "open" | "cloze";
  question_text: string;
  explanation: string;
  reference_answer: string;
  source_page: number | null;
  topic: string;
  multiple_correct: boolean;
  validated_by_user: boolean;
  answers: QuizAnswerOption[];
}

export interface QuizItem {
  id: number;
  title: string;
  quiz_type: string;
  difficulty: string;
  mode: "training" | "exam";
  time_limit_minutes: number | null;
  immediate_correction: boolean;
  shuffle_questions: boolean;
  shuffle_answers: boolean;
  subject_id: number | null;
  document_id: number | null;
  disclaimer_domain: string;
  created_at: string;
  questions: QuizQuestionItem[];
}

export interface SummaryItem {
  id: number;
  title: string;
  summary_type: string;
  content_markdown: string;
  subject_id: number | null;
  document_id: number | null;
  created_at: string;
}

export interface DashboardStats {
  documents_count: number;
  subjects_count: number;
  flashcards_count: number;
  mastered_flashcards_count: number;
  due_flashcards_count: number;
  quizzes_completed_count: number;
  total_study_seconds: number;
  average_success_rate: number;
  weak_topics: { topic: string; count: number }[];
  best_subjects: { subject_id: number; name: string; color: string; average_percentage: number; attempts: number }[];
  weakest_subjects: { subject_id: number; name: string; color: string; average_percentage: number; attempts: number }[];
  daily_progression: { label: string; minutes: number; quizzes: number; score: number }[];
  recent_activities: { type: string; title: string; status: string; timestamp: string }[];
}

export function extractApiError(err: unknown): string {
  if (axios.isAxiosError(err)) {
    const detail = err.response?.data?.detail;
    if (typeof detail === "string") return detail;
    return err.message;
  }
  return err instanceof Error ? err.message : "Erreur inconnue";
}
