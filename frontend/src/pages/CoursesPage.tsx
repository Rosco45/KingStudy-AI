import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertTriangle,
  Bot,
  CheckCircle2,
  Eye,
  FileText,
  FileUp,
  Layers,
  Loader2,
  RefreshCw,
  Search,
  Sparkles,
  Trash2,
} from "lucide-react";
import {
  api,
  apiUrl,
  extractApiError,
  type DocumentItem,
  type SubjectItem,
} from "@/lib/api";
import { formatBytes } from "@/lib/utils";
import { Badge, Button, Card, Input, ProgressBar, Select } from "@/components/ui/primitives";

export function CoursesPage() {
  const queryClient = useQueryClient();
  const navigate = useNavigate();

  const [search, setSearch] = useState("");
  const [subjectFilter, setSubjectFilter] = useState<string>("");
  const [selectedSubjectId, setSelectedSubjectId] = useState<string>("");
  const [chapterTitle, setChapterTitle] = useState("");
  const [isDragging, setIsDragging] = useState(false);
  const [uploadError, setUploadError] = useState("");
  const [previewDoc, setPreviewDoc] = useState<DocumentItem | null>(null);

  const { data: subjects = [] } = useQuery<SubjectItem[]>({
    queryKey: ["subjects"],
    queryFn: async () => (await api.get("/subjects")).data,
  });

  const { data: documents = [], isLoading } = useQuery<DocumentItem[]>({
    queryKey: ["documents", search, subjectFilter],
    queryFn: async () => {
      const params: Record<string, string> = {};
      if (search.trim()) params.search = search.trim();
      if (subjectFilter) params.subject_id = subjectFilter;
      return (await api.get("/documents", { params })).data;
    },
    refetchInterval: (query) => {
      const docs = query.state.data;
      if (docs?.some((d) => d.analysis_status === "pending" || d.analysis_status === "processing")) {
        return 1500;
      }
      return false;
    },
  });

  const uploadMutation = useMutation({
    mutationFn: async (files: FileList | File[]) => {
      setUploadError("");
      const formData = new FormData();
      Array.from(files).forEach((f) => formData.append("files", f));
      if (selectedSubjectId) formData.append("subject_id", selectedSubjectId);
      if (chapterTitle.trim()) formData.append("chapter_title", chapterTitle.trim());
      formData.append("auto_analyze", "true");
      return (await api.post("/documents/upload", formData)).data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["documents"] });
      queryClient.invalidateQueries({ queryKey: ["statistics"] });
      setChapterTitle("");
    },
    onError: (err) => setUploadError(extractApiError(err)),
  });

  const deleteMutation = useMutation({
    mutationFn: async (id: number) => (await api.delete(`/documents/${id}`)).data,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["documents"] });
      queryClient.invalidateQueries({ queryKey: ["statistics"] });
      if (previewDoc) setPreviewDoc(null);
    },
  });

  const reanalyzeMutation = useMutation({
    mutationFn: async (id: number) => (await api.post(`/documents/${id}/analyze?force=true`)).data,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["documents"] }),
  });

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
    if (e.dataTransfer.files?.length) {
      uploadMutation.mutate(e.dataTransfer.files);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Mes cours</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Importez vos fichiers PDF, Word (.docx) ou texte (.txt) pour les analyser localement.
          </p>
        </div>
      </div>

      {/* Upload Dropzone */}
      <Card
        onDragOver={(e) => {
          e.preventDefault();
          setIsDragging(true);
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={handleDrop}
        className={`border-2 border-dashed transition-all ${
          isDragging
            ? "border-[#6D5DFC] bg-[#6D5DFC]/5"
            : "border-slate-300 dark:border-slate-700"
        }`}
      >
        <div className="flex flex-col items-center justify-center gap-4 py-4 text-center">
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-[#6D5DFC]/10 text-[#6D5DFC]">
            {uploadMutation.isPending ? (
              <Loader2 className="h-6 w-6 animate-spin" />
            ) : (
              <FileUp className="h-6 w-6" />
            )}
          </div>
          <div>
            <p className="font-semibold">Glissez-déposez un ou plusieurs cours ici</p>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Formats supportés : PDF (natifs ou scannés via OCR), DOCX, TXT — jusqu'à 100 Mo
            </p>
          </div>

          <div className="flex w-full max-w-2xl flex-wrap items-center justify-center gap-3">
            <Select
              className="w-48"
              value={selectedSubjectId}
              onChange={(e) => setSelectedSubjectId(e.target.value)}
            >
              <option value="">Matière (optionnel)</option>
              {subjects.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.name}
                </option>
              ))}
            </Select>
            <Input
              className="w-52"
              placeholder="Chapitre (optionnel)"
              value={chapterTitle}
              onChange={(e) => setChapterTitle(e.target.value)}
            />
            <label className="cursor-pointer">
              <input
                type="file"
                multiple
                accept=".pdf,.docx,.txt"
                className="hidden"
                onChange={(e) => {
                  if (e.target.files?.length) uploadMutation.mutate(e.target.files);
                  e.target.value = "";
                }}
              />
              <span className="inline-flex items-center gap-2 rounded-xl bg-[#6D5DFC] px-4 py-2 text-sm font-medium text-white shadow-sm hover:bg-[#5B4CE8]">
                <FileUp className="h-4 w-4" />
                Choisir des fichiers
              </span>
            </label>
          </div>

          {uploadError && (
            <div className="rounded-xl bg-red-50 px-4 py-2 text-xs text-red-700 dark:bg-red-950/50 dark:text-red-300">
              {uploadError}
            </div>
          )}
        </div>
      </Card>

      {/* Search & Filters */}
      <div className="flex flex-wrap items-center gap-3">
        <div className="relative flex-1 min-w-[220px]">
          <Search className="absolute left-3.5 top-2.5 h-4 w-4 text-slate-400" />
          <Input
            className="pl-10"
            placeholder="Rechercher un cours..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
        <Select
          className="w-52"
          value={subjectFilter}
          onChange={(e) => setSubjectFilter(e.target.value)}
        >
          <option value="">Toutes les matières</option>
          {subjects.map((s) => (
            <option key={s.id} value={s.id}>
              {s.name}
            </option>
          ))}
        </Select>
      </div>

      {/* Document List */}
      {isLoading ? (
        <div className="py-12 text-center text-sm text-slate-500">Chargement des cours...</div>
      ) : documents.length === 0 ? (
        <Card className="py-12 text-center">
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Aucun cours trouvé. Importez votre premier document ci-dessus.
          </p>
        </Card>
      ) : (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {documents.map((doc) => (
            <Card key={doc.id} className="flex flex-col justify-between gap-4">
              <div className="space-y-2">
                <div className="flex items-start justify-between gap-2">
                  <div className="flex items-center gap-3 min-w-0">
                    <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-[#2563EB]/10 text-[#2563EB]">
                      <FileText className="h-5 w-5" />
                    </div>
                    <div className="min-w-0">
                      <h3 className="truncate font-semibold">{doc.original_filename}</h3>
                      <p className="text-xs text-slate-500 dark:text-slate-400">
                        {doc.file_type.toUpperCase()} • {doc.page_count} page(s) •{" "}
                        {formatBytes(doc.file_size)} •{" "}
                        {new Date(doc.created_at).toLocaleDateString("fr-FR")}
                      </p>
                    </div>
                  </div>
                  <StatusBadge status={doc.analysis_status} />
                </div>

                {(doc.analysis_status === "pending" || doc.analysis_status === "processing") && (
                  <div className="space-y-1">
                    <ProgressBar value={doc.analysis_progress} />
                    <p className="text-xs text-slate-500">{doc.analysis_message}</p>
                  </div>
                )}

                {doc.ocr_quality_warning && (
                  <div className="flex items-start gap-2 rounded-xl bg-amber-50 p-2.5 text-xs text-amber-800 dark:bg-amber-950/40 dark:text-amber-200">
                    <AlertTriangle className="h-4 w-4 shrink-0 text-[#F59E0B]" />
                    <span>{doc.ocr_quality_warning}</span>
                  </div>
                )}

                {doc.extracted_metadata?.key_concepts &&
                  doc.extracted_metadata.key_concepts.length > 0 && (
                    <div className="flex flex-wrap gap-1.5 pt-1">
                      {doc.extracted_metadata.key_concepts.slice(0, 6).map((kw) => (
                        <Badge key={kw} variant="default">
                          {kw}
                        </Badge>
                      ))}
                    </div>
                  )}
              </div>

              <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-3 dark:border-slate-800">
                <div className="flex flex-wrap gap-1.5">
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => setPreviewDoc(doc)}
                  >
                    <Eye className="h-3.5 w-3.5" /> Aperçu
                  </Button>
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => reanalyzeMutation.mutate(doc.id)}
                    disabled={reanalyzeMutation.isPending}
                  >
                    <RefreshCw className="h-3.5 w-3.5" /> Réanalyser
                  </Button>
                  {doc.analysis_status === "completed" && (
                    <>
                      <Button
                        size="sm"
                        variant="ghost"
                        onClick={() => navigate(`/quizzes?doc=${doc.id}`)}
                      >
                        <Sparkles className="h-3.5 w-3.5 text-[#6D5DFC]" /> QCM
                      </Button>
                      <Button
                        size="sm"
                        variant="ghost"
                        onClick={() => navigate(`/flashcards?doc=${doc.id}`)}
                      >
                        <Layers className="h-3.5 w-3.5 text-[#14B8A6]" /> Cartes
                      </Button>
                      <Button
                        size="sm"
                        variant="ghost"
                        onClick={() => navigate(`/assistant?doc=${doc.id}`)}
                      >
                        <Bot className="h-3.5 w-3.5 text-[#2563EB]" /> IA
                      </Button>
                    </>
                  )}
                </div>
                <Button
                  size="sm"
                  variant="ghost"
                  className="text-red-500 hover:bg-red-50 dark:hover:bg-red-950/30"
                  onClick={() => deleteMutation.mutate(doc.id)}
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </Button>
              </div>
            </Card>
          ))}
        </div>
      )}

      {/* Document Preview Modal */}
      {previewDoc && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4 backdrop-blur-sm">
          <div className="flex h-[85vh] w-full max-w-5xl flex-col overflow-hidden rounded-2xl bg-white shadow-2xl dark:bg-slate-900">
            <div className="flex items-center justify-between border-b border-slate-200 px-5 py-3 dark:border-slate-800">
              <div className="font-semibold">{previewDoc.original_filename}</div>
              <Button size="sm" variant="outline" onClick={() => setPreviewDoc(null)}>
                Fermer
              </Button>
            </div>
            <div className="flex-1 overflow-auto p-4">
              {previewDoc.file_type === "pdf" ? (
                <iframe
                  src={apiUrl(`/documents/${previewDoc.id}/file`)}
                  className="h-full w-full rounded-xl border border-slate-200 dark:border-slate-700"
                  title={previewDoc.original_filename}
                />
              ) : (
                <DocumentTextViewer docId={previewDoc.id} />
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

function DocumentTextViewer({ docId }: { docId: number }) {
  const { data: pages = [] } = useQuery<{ page_number: number; text_content: string }[]>({
    queryKey: ["doc-pages", docId],
    queryFn: async () => (await api.get(`/documents/${docId}/pages`)).data,
  });

  return (
    <div className="space-y-4">
      {pages.map((p) => (
        <Card key={p.page_number}>
          <div className="mb-2 text-xs font-semibold text-[#6D5DFC]">Page {p.page_number}</div>
          <pre className="whitespace-pre-wrap font-sans text-sm leading-relaxed">
            {p.text_content}
          </pre>
        </Card>
      ))}
    </div>
  );
}

function StatusBadge({ status }: { status: string }) {
  if (status === "completed") {
    return (
      <Badge variant="success">
        <CheckCircle2 className="h-3 w-3" /> Analysé
      </Badge>
    );
  }
  if (status === "failed") {
    return <Badge variant="danger">Erreur</Badge>;
  }
  return (
    <Badge variant="warning">
      <Loader2 className="h-3 w-3 animate-spin" /> En cours
    </Badge>
  );
}
