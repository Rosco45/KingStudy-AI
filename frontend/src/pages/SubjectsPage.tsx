import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { BookOpen, FolderPlus, Plus, Trash2 } from "lucide-react";
import { api, extractApiError, type FolderItem, type SubjectItem } from "@/lib/api";
import { Badge, Button, Card, Input } from "@/components/ui/primitives";

const COLORS = ["#6D5DFC", "#2563EB", "#14B8A6", "#22C55E", "#F59E0B", "#EF4444", "#EC4899"];

export function SubjectsPage() {
  const queryClient = useQueryClient();
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [color, setColor] = useState(COLORS[0]);
  const [error, setError] = useState("");
  const [activeSubjectId, setActiveSubjectId] = useState<number | null>(null);
  const [folderName, setFolderName] = useState("");

  const { data: subjects = [] } = useQuery<SubjectItem[]>({
    queryKey: ["subjects"],
    queryFn: async () => (await api.get("/subjects")).data,
  });

  const { data: folders = [] } = useQuery<FolderItem[]>({
    queryKey: ["folders", activeSubjectId],
    enabled: activeSubjectId !== null,
    queryFn: async () => (await api.get(`/subjects/${activeSubjectId}/folders`)).data,
  });

  const createSubject = useMutation({
    mutationFn: async () =>
      (await api.post("/subjects", { name, description, color, icon: "BookOpen" })).data,
    onSuccess: () => {
      setName("");
      setDescription("");
      setError("");
      queryClient.invalidateQueries({ queryKey: ["subjects"] });
      queryClient.invalidateQueries({ queryKey: ["statistics"] });
    },
    onError: (err) => setError(extractApiError(err)),
  });

  const deleteSubject = useMutation({
    mutationFn: async (id: number) => (await api.delete(`/subjects/${id}`)).data,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["subjects"] });
      queryClient.invalidateQueries({ queryKey: ["statistics"] });
    },
  });

  const createFolder = useMutation({
    mutationFn: async () =>
      (await api.post("/subjects/folders", { subject_id: activeSubjectId, name: folderName })).data,
    onSuccess: () => {
      setFolderName("");
      queryClient.invalidateQueries({ queryKey: ["folders", activeSubjectId] });
    },
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Mes matières</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Organisez vos cours, chapitres, flashcards et QCM par matière.
        </p>
      </div>

      {/* Create Subject */}
      <Card>
        <h2 className="mb-3 text-base font-semibold">Nouvelle matière</h2>
        <div className="flex flex-wrap items-center gap-3">
          <Input
            className="w-56"
            placeholder="Nom (ex: Informatique, Droit...)"
            value={name}
            onChange={(e) => setName(e.target.value)}
          />
          <Input
            className="flex-1 min-w-[200px]"
            placeholder="Description courte (optionnel)"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
          />
          <div className="flex items-center gap-1.5">
            {COLORS.map((c) => (
              <button
                key={c}
                onClick={() => setColor(c)}
                className={`h-6 w-6 rounded-full transition-transform ${
                  color === c ? "scale-125 ring-2 ring-slate-400" : ""
                }`}
                style={{ backgroundColor: c }}
                aria-label={`Couleur ${c}`}
              />
            ))}
          </div>
          <Button
            onClick={() => createSubject.mutate()}
            disabled={!name.trim() || createSubject.isPending}
          >
            <Plus className="h-4 w-4" /> Ajouter
          </Button>
        </div>
        {error && <p className="mt-2 text-xs text-red-500">{error}</p>}
      </Card>

      {/* Subject Cards */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
        {subjects.map((s) => (
          <Card key={s.id} className="flex flex-col justify-between gap-4">
            <div className="flex items-start justify-between gap-3">
              <div className="flex items-center gap-3">
                <div
                  className="flex h-11 w-11 items-center justify-center rounded-xl text-white shadow-sm"
                  style={{ backgroundColor: s.color }}
                >
                  <BookOpen className="h-5 w-5" />
                </div>
                <div>
                  <h3 className="font-semibold">{s.name}</h3>
                  <p className="text-xs text-slate-500 dark:text-slate-400">
                    {s.description || "Aucune description"}
                  </p>
                </div>
              </div>
              <Badge variant="primary">{s.document_count} cours</Badge>
            </div>

            {activeSubjectId === s.id && (
              <div className="space-y-2 rounded-xl bg-slate-50 p-3 dark:bg-slate-800/60">
                <div className="text-xs font-semibold text-slate-500">Dossiers / Chapitres</div>
                {folders.map((f) => (
                  <div key={f.id} className="text-xs font-medium">
                    • {f.name}
                  </div>
                ))}
                <div className="flex gap-2 pt-1">
                  <Input
                    className="h-8 text-xs"
                    placeholder="Nom du chapitre..."
                    value={folderName}
                    onChange={(e) => setFolderName(e.target.value)}
                  />
                  <Button
                    size="sm"
                    onClick={() => createFolder.mutate()}
                    disabled={!folderName.trim()}
                  >
                    +
                  </Button>
                </div>
              </div>
            )}

            <div className="flex items-center justify-between border-t border-slate-100 pt-3 dark:border-slate-800">
              <Button
                size="sm"
                variant="outline"
                onClick={() => setActiveSubjectId(activeSubjectId === s.id ? null : s.id)}
              >
                <FolderPlus className="h-3.5 w-3.5" /> Chapitres
              </Button>
              <Button
                size="sm"
                variant="ghost"
                className="text-red-500"
                onClick={() => deleteSubject.mutate(s.id)}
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
