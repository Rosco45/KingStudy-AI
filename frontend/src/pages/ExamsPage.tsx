import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { GraduationCap, Loader2, Play, Sparkles, Trash2 } from "lucide-react";
import { api, extractApiError, type DocumentItem } from "@/lib/api";
import { newTaskId } from "@/lib/utils";
import { Badge, Button, Card, Input, Select } from "@/components/ui/primitives";

interface ExamItem {
  id: number;
  title: string;
  difficulty: string;
  duration_minutes: number;
  total_points: number;
  quiz_id: number;
  question_types: string[];
}

export function ExamsPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const [title, setTitle] = useState("Examen blanc");
  const [selectedDocIds, setSelectedDocIds] = useState<number[]>([]);
  const [selectedTypes, setSelectedTypes] = useState<string[]>(["qcm", "true_false"]);
  const [questionCount, setQuestionCount] = useState(10);
  const [durationMinutes, setDurationMinutes] = useState(30);
  const [difficulty, setDifficulty] = useState<"facile" | "moyen" | "difficile">("moyen");
  const [error, setError] = useState("");

  const { data: docs = [] } = useQuery<DocumentItem[]>({
    queryKey: ["documents"],
    queryFn: async () => (await api.get("/documents")).data,
  });

  const { data: exams = [] } = useQuery<ExamItem[]>({
    queryKey: ["exams"],
    queryFn: async () => (await api.get("/exams")).data,
  });

  const analyzedDocs = docs.filter((d) => d.analysis_status === "completed");

  const createMutation = useMutation({
    mutationFn: async () => {
      setError("");
      return (
        await api.post("/exams/create", {
          title,
          document_ids: selectedDocIds,
          question_types: selectedTypes,
          question_count: questionCount,
          duration_minutes: durationMinutes,
          difficulty,
          task_id: newTaskId(),
        })
      ).data;
    },
    onSuccess: (res) => {
      queryClient.invalidateQueries({ queryKey: ["exams"] });
      queryClient.invalidateQueries({ queryKey: ["quizzes"] });
      if (res.quiz_id) {
        navigate(`/quizzes?quiz=${res.quiz_id}`);
      }
    },
    onError: (err) => setError(extractApiError(err)),
  });

  const deleteMutation = useMutation({
    mutationFn: async (id: number) => (await api.delete(`/exams/${id}`)).data,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["exams"] }),
  });

  const toggleDoc = (id: number) => {
    setSelectedDocIds((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]
    );
  };

  const toggleType = (t: string) => {
    setSelectedTypes((prev) =>
      prev.includes(t) ? (prev.length > 1 ? prev.filter((x) => x !== t) : prev) : [...prev, t]
    );
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Examens blancs</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Combinez plusieurs cours et plusieurs formats de questions dans un examen chronométré.
        </p>
      </div>

      <Card className="space-y-4">
        <div className="grid grid-cols-1 gap-3 md:grid-cols-4">
          <Input
            placeholder="Titre de l'examen"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
          />
          <Input
            type="number"
            min={2}
            max={50}
            value={questionCount}
            onChange={(e) => setQuestionCount(Number(e.target.value))}
            placeholder="Nb questions"
          />
          <Input
            type="number"
            min={5}
            max={240}
            value={durationMinutes}
            onChange={(e) => setDurationMinutes(Number(e.target.value))}
            placeholder="Durée (min)"
          />
          <Select value={difficulty} onChange={(e) => setDifficulty(e.target.value as any)}>
            <option value="facile">Facile</option>
            <option value="moyen">Moyen</option>
            <option value="difficile">Difficile</option>
          </Select>
        </div>

        <div className="space-y-2">
          <div className="text-xs font-semibold text-slate-500">Cours inclus :</div>
          <div className="flex flex-wrap gap-2">
            {analyzedDocs.map((d) => (
              <button
                key={d.id}
                onClick={() => toggleDoc(d.id)}
                className={`rounded-xl border px-3 py-1.5 text-xs font-medium transition-all ${
                  selectedDocIds.includes(d.id)
                    ? "border-[#6D5DFC] bg-[#6D5DFC]/10 text-[#6D5DFC]"
                    : "border-slate-200 dark:border-slate-700"
                }`}
              >
                {d.original_filename}
              </button>
            ))}
          </div>
        </div>

        <div className="space-y-2">
          <div className="text-xs font-semibold text-slate-500">Types de questions :</div>
          <div className="flex flex-wrap gap-2">
            {[
              { id: "qcm", label: "QCM" },
              { id: "true_false", label: "Vrai / Faux" },
              { id: "cloze", label: "Textes à trous" },
              { id: "open", label: "Réponse libre" },
            ].map((qt) => (
              <button
                key={qt.id}
                onClick={() => toggleType(qt.id)}
                className={`rounded-xl border px-3 py-1.5 text-xs font-medium ${
                  selectedTypes.includes(qt.id)
                    ? "border-[#14B8A6] bg-[#14B8A6]/10 text-teal-700 dark:text-teal-300"
                    : "border-slate-200 dark:border-slate-700"
                }`}
              >
                {qt.label}
              </button>
            ))}
          </div>
        </div>

        {error && <p className="text-xs text-red-500">{error}</p>}

        <Button
          onClick={() => createMutation.mutate()}
          disabled={selectedDocIds.length === 0 || createMutation.isPending}
        >
          {createMutation.isPending ? (
            <Loader2 className="h-4 w-4 animate-spin" />
          ) : (
            <Sparkles className="h-4 w-4" />
          )}
          Générer et lancer l'examen blanc
        </Button>
      </Card>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        {exams.map((ex) => (
          <Card key={ex.id} className="flex items-center justify-between gap-4">
            <div className="space-y-1">
              <div className="flex items-center gap-2">
                <GraduationCap className="h-5 w-5 text-[#6D5DFC]" />
                <h3 className="font-semibold">{ex.title}</h3>
              </div>
              <div className="flex gap-2">
                <Badge variant="primary">{ex.duration_minutes} min</Badge>
                <Badge variant="default">{ex.difficulty}</Badge>
              </div>
            </div>
            <div className="flex gap-2">
              {ex.quiz_id && (
                <Button size="sm" onClick={() => navigate(`/quizzes?quiz=${ex.quiz_id}`)}>
                  <Play className="h-3.5 w-3.5" /> Passer
                </Button>
              )}
              <Button
                size="sm"
                variant="ghost"
                className="text-red-500"
                onClick={() => deleteMutation.mutate(ex.id)}
              >
                <Trash2 className="h-3.5 w-3.5" />
              </Button>
            </div>
          </Card>
        ))}
      </div>
    </div>
  );
}
