import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  Download,
  Loader2,
  Sparkles,
  Trash2,
  X,
} from "lucide-react";
import {
  api,
  apiUrl,
  extractApiError,
  type DocumentItem,
  type QuizItem,
} from "@/lib/api";
import { newTaskId } from "@/lib/utils";
import { Badge, Button, Card, Input, Select } from "@/components/ui/primitives";

interface QuizResult {
  attempt_id: number;
  quiz_id: number;
  score_on_20: number;
  percentage: number;
  correct_count: number;
  wrong_count: number;
  unanswered_count: number;
  elapsed_seconds: number;
  weak_topics: string[];
  details: {
    question_id: number;
    question_text: string;
    is_correct: boolean;
    is_unanswered: boolean;
    explanation: string;
    source_page: number | null;
    correct_answers: string[];
    reference_answer: string;
  }[];
}

export function QuizzesPage() {
  const queryClient = useQueryClient();
  const [searchParams] = useSearchParams();

  const [docId, setDocId] = useState(searchParams.get("doc") || "");
  const [quizType, setQuizType] = useState<"qcm" | "true_false" | "cloze" | "open">("qcm");
  const [count, setCount] = useState(6);
  const [difficulty, setDifficulty] = useState<"facile" | "moyen" | "difficile">("moyen");
  const [mode, setMode] = useState<"training" | "exam">("training");
  const [multipleCorrect, setMultipleCorrect] = useState(false);
  const [shuffleQuestions, setShuffleQuestions] = useState(false);
  const [error, setError] = useState("");
  const [activeTaskId, setActiveTaskId] = useState<string | null>(null);

  const [activeQuizId, setActiveQuizId] = useState<number | null>(
    searchParams.get("quiz") ? Number(searchParams.get("quiz")) : null
  );
  const [selectedAnswers, setSelectedAnswers] = useState<Record<number, number[]>>({});
  const [textAnswers, setTextAnswers] = useState<Record<number, string>>({});
  const [openEvals, setOpenEvals] = useState<Record<number, any>>({});
  const [elapsedSeconds, setElapsedSeconds] = useState(0);
  const [result, setResult] = useState<QuizResult | null>(null);

  const { data: docs = [] } = useQuery<DocumentItem[]>({
    queryKey: ["documents"],
    queryFn: async () => (await api.get("/documents")).data,
  });

  const { data: quizzes = [] } = useQuery<QuizItem[]>({
    queryKey: ["quizzes"],
    queryFn: async () => (await api.get("/quizzes")).data,
  });

  const activeQuiz = quizzes.find((q) => q.id === activeQuizId) || quizzes[0] || null;
  const analyzedDocs = docs.filter((d) => d.analysis_status === "completed");

  // Timer while taking a quiz
  useEffect(() => {
    if (!activeQuiz || result) return;
    const timer = setInterval(() => setElapsedSeconds((s) => s + 1), 1000);
    return () => clearInterval(timer);
  }, [activeQuiz?.id, result]);

  const generateMutation = useMutation({
    mutationFn: async () => {
      setError("");
      const tid = newTaskId();
      setActiveTaskId(tid);
      return (
        await api.post("/quizzes/generate", {
          document_id: Number(docId),
          quiz_type: quizType,
          count,
          difficulty,
          mode,
          multiple_correct: multipleCorrect,
          shuffle_questions: shuffleQuestions,
          immediate_correction: mode === "training",
          task_id: tid,
        })
      ).data;
    },
    onSuccess: (q: QuizItem) => {
      setActiveTaskId(null);
      setActiveQuizId(q.id);
      setSelectedAnswers({});
      setTextAnswers({});
      setOpenEvals({});
      setElapsedSeconds(0);
      setResult(null);
      queryClient.invalidateQueries({ queryKey: ["quizzes"] });
    },
    onError: (err) => {
      setActiveTaskId(null);
      setError(extractApiError(err));
    },
  });

  const submitMutation = useMutation({
    mutationFn: async () => {
      const answers = activeQuiz!.questions.map((q) => ({
        question_id: q.id,
        selected_answer_ids: selectedAnswers[q.id] || [],
        text_response: textAnswers[q.id] || "",
      }));
      return (
        await api.post(`/quizzes/${activeQuiz!.id}/submit`, {
          answers,
          elapsed_seconds: elapsedSeconds,
        })
      ).data;
    },
    onSuccess: (res: QuizResult) => {
      setResult(res);
      queryClient.invalidateQueries({ queryKey: ["statistics"] });
    },
  });

  const evaluateOpenMutation = useMutation({
    mutationFn: async ({ qId, answer }: { qId: number; answer: string }) =>
      (await api.post("/quizzes/evaluate-open", { question_id: qId, user_answer: answer })).data,
    onSuccess: (data, vars) => {
      setOpenEvals((prev) => ({ ...prev, [vars.qId]: data }));
    },
  });

  const deleteQuizMutation = useMutation({
    mutationFn: async (id: number) => (await api.delete(`/quizzes/${id}`)).data,
    onSuccess: () => {
      setActiveQuizId(null);
      setResult(null);
      queryClient.invalidateQueries({ queryKey: ["quizzes"] });
    },
  });

  const toggleOption = (qId: number, ansId: number, isMulti: boolean) => {
    setSelectedAnswers((prev) => {
      const current = prev[qId] || [];
      if (!isMulti) return { ...prev, [qId]: [ansId] };
      return {
        ...prev,
        [qId]: current.includes(ansId) ? current.filter((x) => x !== ansId) : [...current, ansId],
      };
    });
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">QCM & Exercices interactifs</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Générez des QCM, Vrai/Faux, Textes à trous et Questions ouvertes vérifiables depuis vos cours.
        </p>
      </div>

      {/* Generator */}
      <Card className="space-y-3">
        <div className="flex flex-wrap items-center gap-3">
          <Select className="flex-1 min-w-[200px]" value={docId} onChange={(e) => setDocId(e.target.value)}>
            <option value="">Sélectionner un cours analysé...</option>
            {analyzedDocs.map((d) => (
              <option key={d.id} value={d.id}>
                {d.original_filename}
              </option>
            ))}
          </Select>
          <Select
            className="w-40"
            value={quizType}
            onChange={(e) => setQuizType(e.target.value as any)}
          >
            <option value="qcm">QCM</option>
            <option value="true_false">Vrai / Faux</option>
            <option value="cloze">Textes à trous</option>
            <option value="open">Réponse libre</option>
          </Select>
          <Input
            type="number"
            min={1}
            max={30}
            className="w-20"
            value={count}
            onChange={(e) => setCount(Number(e.target.value))}
          />
          <Select
            className="w-32"
            value={difficulty}
            onChange={(e) => setDifficulty(e.target.value as any)}
          >
            <option value="facile">Facile</option>
            <option value="moyen">Moyen</option>
            <option value="difficile">Difficile</option>
          </Select>
          <Select className="w-36" value={mode} onChange={(e) => setMode(e.target.value as any)}>
            <option value="training">Entraînement</option>
            <option value="exam">Mode Examen</option>
          </Select>
          <Button
            onClick={() => generateMutation.mutate()}
            disabled={!docId || generateMutation.isPending}
          >
            {generateMutation.isPending ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Sparkles className="h-4 w-4" />
            )}
            Générer
          </Button>
          {generateMutation.isPending && activeTaskId && (
            <Button variant="danger" size="sm" onClick={() => api.post(`/ai/cancel/${activeTaskId}`)}>
              <X className="h-4 w-4" /> Annuler
            </Button>
          )}
        </div>

        <div className="flex flex-wrap gap-4 text-xs text-slate-600 dark:text-slate-400">
          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              checked={multipleCorrect}
              onChange={(e) => setMultipleCorrect(e.target.checked)}
            />
            Plusieurs bonnes réponses possibles
          </label>
          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              checked={shuffleQuestions}
              onChange={(e) => setShuffleQuestions(e.target.checked)}
            />
            Mélanger les questions
          </label>
        </div>
        {error && <p className="text-xs text-red-500">{error}</p>}
      </Card>

      {/* Quiz List + Active Quiz */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-4">
        <Card className="space-y-2">
          <h2 className="font-semibold">Mes quiz ({quizzes.length})</h2>
          {quizzes.map((q) => (
            <div key={q.id} className="flex items-center gap-1">
              <button
                onClick={() => {
                  setActiveQuizId(q.id);
                  setSelectedAnswers({});
                  setTextAnswers({});
                  setOpenEvals({});
                  setElapsedSeconds(0);
                  setResult(null);
                }}
                className={`flex-1 truncate rounded-xl px-3 py-2 text-left text-xs font-medium ${
                  activeQuiz?.id === q.id
                    ? "bg-[#6D5DFC]/10 text-[#6D5DFC]"
                    : "hover:bg-slate-100 dark:hover:bg-slate-800"
                }`}
              >
                {q.title}
              </button>
              <button
                onClick={() => deleteQuizMutation.mutate(q.id)}
                className="p-1.5 text-slate-400 hover:text-red-500"
              >
                <Trash2 className="h-3.5 w-3.5" />
              </button>
            </div>
          ))}
        </Card>

        <div className="space-y-4 lg:col-span-3">
          {activeQuiz ? (
            <>
              <Card className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <h2 className="text-lg font-bold">{activeQuiz.title}</h2>
                  <div className="flex flex-wrap gap-2 pt-1">
                    <Badge variant="primary">{activeQuiz.quiz_type.toUpperCase()}</Badge>
                    <Badge variant="default">{activeQuiz.difficulty}</Badge>
                    <Badge variant="accent">
                      <Clock className="h-3 w-3" /> {elapsedSeconds}s
                    </Badge>
                  </div>
                </div>
                <div className="flex gap-2">
                  <a href={apiUrl(`/quizzes/${activeQuiz.id}/export?format=pdf`)}>
                    <Button size="sm" variant="outline">
                      <Download className="h-3.5 w-3.5" /> PDF
                    </Button>
                  </a>
                  <a href={apiUrl(`/quizzes/${activeQuiz.id}/export?format=json`)}>
                    <Button size="sm" variant="outline">
                      JSON
                    </Button>
                  </a>
                </div>
              </Card>

              {activeQuiz.disclaimer_domain && (
                <div className="flex items-center gap-2 rounded-xl border border-amber-300 bg-amber-50 p-3 text-xs text-amber-900 dark:border-amber-700 dark:bg-amber-950/40 dark:text-amber-200">
                  <AlertTriangle className="h-4 w-4 shrink-0 text-[#F59E0B]" />
                  <span>
                    Domaine {activeQuiz.disclaimer_domain} détecté : les réponses générées par l'IA doivent être vérifiées avec votre cours officiel.
                  </span>
                </div>
              )}

              {result && (
                <Card className="border-[#6D5DFC]/40 bg-[#6D5DFC]/5">
                  <div className="flex flex-wrap items-center justify-between gap-4">
                    <div>
                      <h3 className="text-xl font-bold text-[#6D5DFC]">
                        Note : {result.score_on_20} / 20 ({result.percentage}%)
                      </h3>
                      <p className="text-sm text-slate-600 dark:text-slate-300">
                        {result.correct_count} bonne(s) • {result.wrong_count} mauvaise(s) •{" "}
                        {result.unanswered_count} non répondue(s) • Temps : {result.elapsed_seconds}s
                      </p>
                      {result.weak_topics.length > 0 && (
                        <div className="mt-2 flex flex-wrap gap-1.5">
                          <span className="text-xs font-semibold">À revoir :</span>
                          {result.weak_topics.map((t) => (
                            <Badge key={t} variant="warning">
                              {t}
                            </Badge>
                          ))}
                        </div>
                      )}
                    </div>
                    <a
                      href={apiUrl(`/quizzes/${activeQuiz.id}/export?format=pdf&attempt_id=${result.attempt_id}`)}
                    >
                      <Button size="sm">
                        <Download className="h-4 w-4" /> Exporter Correction PDF
                      </Button>
                    </a>
                  </div>
                </Card>
              )}

              {/* Questions */}
              {activeQuiz.questions.map((q, idx) => {
                const detail = result?.details.find((d) => d.question_id === q.id);
                return (
                  <Card key={q.id} className="space-y-3">
                    <div className="flex items-start justify-between gap-2">
                      <h3 className="font-semibold">
                        {idx + 1}. {q.question_text}
                      </h3>
                      {q.source_page && <Badge variant="accent">Page {q.source_page}</Badge>}
                    </div>

                    {q.question_type === "qcm" || q.question_type === "true_false" ? (
                      <div className="space-y-2">
                        {q.answers.map((a) => {
                          const isSelected = (selectedAnswers[q.id] || []).includes(a.id);
                          let style =
                            "border-slate-200 dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-800";
                          if (result) {
                            if (a.is_correct) {
                              style = "border-[#22C55E] bg-emerald-50 dark:bg-emerald-950/30";
                            } else if (isSelected && !a.is_correct) {
                              style = "border-[#EF4444] bg-red-50 dark:bg-red-950/30";
                            }
                          } else if (isSelected) {
                            style = "border-[#6D5DFC] bg-[#6D5DFC]/10";
                          }
                          return (
                            <button
                              key={a.id}
                              disabled={Boolean(result)}
                              onClick={() => toggleOption(q.id, a.id, q.multiple_correct)}
                              className={`flex w-full items-center justify-between rounded-xl border px-4 py-2.5 text-left text-sm transition-all ${style}`}
                            >
                              <span>{a.answer_text}</span>
                              {result && a.justification && (
                                <span className="ml-2 text-xs text-slate-500">
                                  {a.justification}
                                </span>
                              )}
                            </button>
                          );
                        })}
                      </div>
                    ) : (
                      <div className="space-y-2">
                        <textarea
                          rows={q.question_type === "open" ? 3 : 1}
                          disabled={Boolean(result)}
                          value={textAnswers[q.id] || ""}
                          onChange={(e) =>
                            setTextAnswers((prev) => ({ ...prev, [q.id]: e.target.value }))
                          }
                          placeholder={
                            q.question_type === "cloze"
                              ? "Tapez le mot manquant..."
                              : "Rédigez votre réponse..."
                          }
                          className="w-full rounded-xl border border-slate-200 bg-white p-3 text-sm dark:border-slate-700 dark:bg-slate-800"
                        />
                        {q.question_type === "open" && (
                          <Button
                            size="sm"
                            variant="outline"
                            disabled={!textAnswers[q.id]?.trim() || evaluateOpenMutation.isPending}
                            onClick={() =>
                              evaluateOpenMutation.mutate({
                                qId: q.id,
                                answer: textAnswers[q.id],
                              })
                            }
                          >
                            Évaluer avec l'IA
                          </Button>
                        )}
                        {openEvals[q.id] && (
                          <div className="rounded-xl bg-slate-50 p-3 text-xs space-y-1 dark:bg-slate-800">
                            <div className="font-semibold text-[#6D5DFC]">
                              {openEvals[q.id].appreciation} — Note indicative :{" "}
                              {openEvals[q.id].indicative_score_on_20}/20
                            </div>
                            <p>{openEvals[q.id].suggested_answer}</p>
                            <p className="italic text-slate-500">{openEvals[q.id].ai_disclaimer}</p>
                          </div>
                        )}
                      </div>
                    )}

                    {detail && (
                      <div className="rounded-xl bg-slate-50 p-3 text-xs dark:bg-slate-800/70">
                        <span className="font-semibold">Explication : </span>
                        {detail.explanation || detail.reference_answer}
                      </div>
                    )}
                  </Card>
                );
              })}

              {!result && (
                <div className="flex justify-end">
                  <Button size="lg" onClick={() => submitMutation.mutate()}>
                    <CheckCircle2 className="h-5 w-5" /> Terminer et corriger
                  </Button>
                </div>
              )}
            </>
          ) : (
            <Card className="py-16 text-center text-sm text-slate-500">
              Générez un quiz à partir d'un cours analysé pour commencer.
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
