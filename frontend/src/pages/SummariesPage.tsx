import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Download, FileText, Loader2, Sparkles, Trash2, X } from "lucide-react";
import { api, apiUrl, extractApiError, type DocumentItem, type SummaryItem } from "@/lib/api";
import { newTaskId } from "@/lib/utils";
import { Badge, Button, Card, Select } from "@/components/ui/primitives";
import { MarkdownRenderer } from "@/components/MarkdownRenderer";

const SUMMARY_TYPES = [
  { value: "short", label: "Résumé court" },
  { value: "detailed", label: "Résumé détaillé" },
  { value: "sheet", label: "Fiche de révision" },
  { value: "definitions", label: "Définitions importantes" },
  { value: "key_points", label: "Points essentiels à retenir" },
  { value: "exam_questions", label: "Questions probables d'examen" },
  { value: "outline", label: "Plan du cours" },
  { value: "concepts", label: "Concepts fondamentaux" },
];

export function SummariesPage() {
  const queryClient = useQueryClient();
  const [docId, setDocId] = useState("");
  const [summaryType, setSummaryType] = useState("short");
  const [selectedSummaryId, setSelectedSummaryId] = useState<number | null>(null);
  const [error, setError] = useState("");
  const [activeTaskId, setActiveTaskId] = useState<string | null>(null);

  const { data: docs = [] } = useQuery<DocumentItem[]>({
    queryKey: ["documents"],
    queryFn: async () => (await api.get("/documents")).data,
  });

  const { data: summaries = [] } = useQuery<SummaryItem[]>({
    queryKey: ["summaries"],
    queryFn: async () => (await api.get("/summaries")).data,
  });

  const analyzedDocs = docs.filter((d) => d.analysis_status === "completed");
  const activeSummary = summaries.find((s) => s.id === selectedSummaryId) || summaries[0] || null;

  const generateMutation = useMutation({
    mutationFn: async () => {
      setError("");
      const tid = newTaskId();
      setActiveTaskId(tid);
      return (
        await api.post("/summaries/generate", {
          document_id: Number(docId),
          summary_type: summaryType,
          task_id: tid,
        })
      ).data;
    },
    onSuccess: (s: SummaryItem) => {
      setActiveTaskId(null);
      setSelectedSummaryId(s.id);
      queryClient.invalidateQueries({ queryKey: ["summaries"] });
    },
    onError: (err) => {
      setActiveTaskId(null);
      setError(extractApiError(err));
    },
  });

  const deleteMutation = useMutation({
    mutationFn: async (id: number) => (await api.delete(`/summaries/${id}`)).data,
    onSuccess: () => {
      setSelectedSummaryId(null);
      queryClient.invalidateQueries({ queryKey: ["summaries"] });
    },
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Résumés & Fiches de révision</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Générez des synthèses, plans, définitions et fiches exportables en PDF et Markdown.
        </p>
      </div>

      <Card>
        <div className="flex flex-wrap items-center gap-3">
          <Select className="flex-1 min-w-[220px]" value={docId} onChange={(e) => setDocId(e.target.value)}>
            <option value="">Sélectionner un cours analysé...</option>
            {analyzedDocs.map((d) => (
              <option key={d.id} value={d.id}>
                {d.original_filename}
              </option>
            ))}
          </Select>
          <Select
            className="w-60"
            value={summaryType}
            onChange={(e) => setSummaryType(e.target.value)}
          >
            {SUMMARY_TYPES.map((st) => (
              <option key={st.value} value={st.value}>
                {st.label}
              </option>
            ))}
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
        {error && <p className="mt-2 text-xs text-red-500">{error}</p>}
      </Card>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-4">
        <Card className="space-y-2">
          <h2 className="font-semibold">Fiches générées ({summaries.length})</h2>
          {summaries.map((s) => (
            <div key={s.id} className="flex items-center gap-1">
              <button
                onClick={() => setSelectedSummaryId(s.id)}
                className={`flex-1 truncate rounded-xl px-3 py-2 text-left text-xs font-medium ${
                  activeSummary?.id === s.id
                    ? "bg-[#6D5DFC]/10 text-[#6D5DFC]"
                    : "hover:bg-slate-100 dark:hover:bg-slate-800"
                }`}
              >
                {s.title}
              </button>
              <button
                onClick={() => deleteMutation.mutate(s.id)}
                className="p-1.5 text-slate-400 hover:text-red-500"
              >
                <Trash2 className="h-3.5 w-3.5" />
              </button>
            </div>
          ))}
        </Card>

        <Card className="lg:col-span-3">
          {activeSummary ? (
            <div className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-3 dark:border-slate-800">
                <div className="flex items-center gap-2">
                  <FileText className="h-5 w-5 text-[#6D5DFC]" />
                  <h2 className="font-bold">{activeSummary.title}</h2>
                  <Badge variant="accent">{activeSummary.summary_type}</Badge>
                </div>
                <div className="flex gap-2">
                  <a href={apiUrl(`/summaries/${activeSummary.id}/export?format=pdf`)}>
                    <Button size="sm" variant="outline">
                      <Download className="h-3.5 w-3.5" /> PDF
                    </Button>
                  </a>
                  <a href={apiUrl(`/summaries/${activeSummary.id}/export?format=md`)}>
                    <Button size="sm" variant="outline">
                      <Download className="h-3.5 w-3.5" /> Markdown
                    </Button>
                  </a>
                </div>
              </div>
              <MarkdownRenderer content={activeSummary.content_markdown} />
            </div>
          ) : (
            <div className="py-16 text-center text-sm text-slate-500">
              Sélectionnez ou générez un résumé pour l'afficher ici.
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
