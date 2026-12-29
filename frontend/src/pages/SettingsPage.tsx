import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  CheckCircle2,
  Database,
  Download,
  RefreshCw,
  Save,
  Trash2,
  Upload,
  XCircle,
} from "lucide-react";
import { api, apiUrl, extractApiError, type AppSettings, type HealthResponse } from "@/lib/api";
import { useAppStore } from "@/store/useAppStore";
import { formatBytes } from "@/lib/utils";
import { Badge, Button, Card, Input, Select } from "@/components/ui/primitives";

export function SettingsPage() {
  const queryClient = useQueryClient();
  const { setTheme, setLanguage } = useAppStore();

  const { data: settings } = useQuery<AppSettings>({
    queryKey: ["settings"],
    queryFn: async () => (await api.get("/settings")).data,
  });

  const { data: health, refetch: refetchHealth } = useQuery<HealthResponse>({
    queryKey: ["health"],
    queryFn: async () => (await api.get("/health")).data,
  });

  const { data: ggufData } = useQuery<{ models: string[] }>({
    queryKey: ["gguf-models"],
    queryFn: async () => (await api.get("/ai/gguf-models")).data,
  });

  const [form, setForm] = useState<Partial<AppSettings>>({});
  const [statusMsg, setStatusMsg] = useState("");

  useEffect(() => {
    if (settings) setForm(settings);
  }, [settings]);

  const saveMutation = useMutation({
    mutationFn: async () => (await api.put("/settings", form)).data,
    onSuccess: (updated: AppSettings) => {
      setTheme(updated.theme, false);
      setLanguage(updated.language, false);
      setStatusMsg("Paramètres enregistrés avec succès.");
      queryClient.invalidateQueries({ queryKey: ["settings"] });
      queryClient.invalidateQueries({ queryKey: ["health"] });
    },
    onError: (err) => setStatusMsg(extractApiError(err)),
  });

  const restoreMutation = useMutation({
    mutationFn: async (file: File) => {
      const fd = new FormData();
      fd.append("file", file);
      return (await api.post("/restore", fd)).data;
    },
    onSuccess: () => {
      setStatusMsg("Sauvegarde restaurée avec succès.");
      queryClient.invalidateQueries();
    },
    onError: (err) => setStatusMsg(extractApiError(err)),
  });

  const resetMutation = useMutation({
    mutationFn: async () => (await api.delete("/data/reset")).data,
    onSuccess: () => {
      setStatusMsg("Toutes les données locales ont été supprimées.");
      queryClient.invalidateQueries();
    },
  });

  const activeProviderStatus =
    health?.providers?.[form.ai_provider || health.active_provider || "llamacpp"];

  return (
    <div className="space-y-6 max-w-4xl">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Paramètres</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Configurez votre moteur d'IA locale, l'OCR, la langue, l'apparence et vos sauvegardes.
        </p>
      </div>

      {/* Diagnostic Backend & IA */}
      <Card className="space-y-3">
        <div className="flex items-center justify-between">
          <h2 className="text-base font-semibold">État du système local</h2>
          <Button size="sm" variant="outline" onClick={() => refetchHealth()}>
            <RefreshCw className="h-3.5 w-3.5" /> Vérifier
          </Button>
        </div>
        <div className="flex flex-wrap gap-3 text-xs">
          <Badge variant={health?.status === "ok" ? "success" : "danger"}>
            {health?.status === "ok" ? (
              <CheckCircle2 className="h-3.5 w-3.5" />
            ) : (
              <XCircle className="h-3.5 w-3.5" />
            )}
            Backend FastAPI : {health?.status === "ok" ? "Connecté" : "Hors ligne"}
          </Badge>
          <Badge variant={health?.ai_ready ? "success" : "warning"}>
            IA ({health?.active_provider}) : {health?.ai_ready ? "Prête" : "Non prête"}
          </Badge>
          <Badge variant={health?.tesseract_available ? "success" : "default"}>
            Tesseract OCR : {health?.tesseract_available ? "Installé" : "Non détecté"}
          </Badge>
          <Badge variant="default">
            <Database className="h-3.5 w-3.5" /> Stockage : {formatBytes(health?.storage_bytes ?? 0)}
          </Badge>
        </div>

        {activeProviderStatus && !activeProviderStatus.available && (
          <div className="rounded-xl bg-amber-50 p-3 text-xs text-amber-900 whitespace-pre-line dark:bg-amber-950/40 dark:text-amber-200">
            <div className="font-semibold">{activeProviderStatus.message}</div>
            <div className="mt-1">{activeProviderStatus.setup_instructions}</div>
          </div>
        )}
      </Card>

      {/* AI Engine Configuration */}
      <Card className="space-y-4">
        <h2 className="text-base font-semibold">Intelligence Artificielle Locale</h2>
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          <div>
            <label className="mb-1 block text-xs font-medium">Moteur IA principal</label>
            <Select
              value={form.ai_provider || "llamacpp"}
              onChange={(e) => {
                const next = e.target.value as any;
                let nextModel = form.ai_model;
                if (next === "gemini" && !String(nextModel || "").includes("gemini")) {
                  nextModel = "gemini-2.5-flash";
                } else if (next === "groq" && !String(nextModel || "").includes("llama")) {
                  nextModel = "llama-3.3-70b-versatile";
                }
                setForm({
                  ...form,
                  ai_provider: next,
                  ai_model: nextModel,
                });
              }}
            >
              <option value="llamacpp">llama.cpp (GGUF local, sans serveur)</option>
              <option value="ollama">Ollama (serveur local)</option>
              <option value="lmstudio">LM Studio (API locale OpenAI)</option>
              <option value="groq">Groq API (Gratuit sans CB &amp; Ultra-rapide)</option>
              <option value="gemini">Google Gemini API (Rapide — Cloud)</option>
              <option value="remote" disabled>
                Autre API distante (désactivé)
              </option>
            </Select>
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium">Modèle actif (ex: qwen3:4b)</label>
            <Input
              value={form.ai_model || ""}
              onChange={(e) => setForm({ ...form, ai_model: e.target.value })}
            />
          </div>

          {form.ai_provider === "llamacpp" && (
            <>
              <div className="md:col-span-2">
                <label className="mb-1 block text-xs font-medium">
                  Chemin du modèle GGUF local ({ggufData?.models?.length ?? 0} détecté(s) dans data/models)
                </label>
                <Input
                  placeholder="/chemin/vers/Qwen3-4B-Q4_K_M.gguf"
                  value={form.llamacpp_model_path || ""}
                  onChange={(e) => setForm({ ...form, llamacpp_model_path: e.target.value })}
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium">Threads CPU</label>
                <Input
                  type="number"
                  min={1}
                  max={64}
                  value={form.llamacpp_threads ?? 4}
                  onChange={(e) => setForm({ ...form, llamacpp_threads: Number(e.target.value) })}
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium">Taille du contexte (tokens)</label>
                <Input
                  type="number"
                  min={512}
                  max={32768}
                  value={form.llamacpp_ctx_size ?? 4096}
                  onChange={(e) => setForm({ ...form, llamacpp_ctx_size: Number(e.target.value) })}
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium">Couches GPU (0 = CPU uniquement)</label>
                <Input
                  type="number"
                  min={0}
                  max={200}
                  value={form.llamacpp_gpu_layers ?? 0}
                  onChange={(e) => setForm({ ...form, llamacpp_gpu_layers: Number(e.target.value) })}
                />
              </div>
            </>
          )}

          {form.ai_provider === "ollama" && (
            <>
              <div>
                <label className="mb-1 block text-xs font-medium">Adresse locale d'Ollama</label>
                <Input
                  value={form.ollama_url || ""}
                  onChange={(e) => setForm({ ...form, ollama_url: e.target.value })}
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium">Modèle d'embeddings</label>
                <Input
                  value={form.embedding_model || ""}
                  onChange={(e) => setForm({ ...form, embedding_model: e.target.value })}
                />
              </div>
              {health?.providers?.ollama?.models && health.providers.ollama.models.length > 0 && (
                <div className="md:col-span-2">
                  <label className="mb-1 block text-xs font-medium">Modèles Ollama installés</label>
                  <div className="flex flex-wrap gap-2">
                    {health.providers.ollama.models.map((m) => (
                      <button
                        key={m}
                        onClick={() => setForm({ ...form, ai_model: m })}
                        className={`rounded-lg border px-2.5 py-1 text-xs ${
                          form.ai_model === m
                            ? "border-[#6D5DFC] bg-[#6D5DFC]/10 text-[#6D5DFC]"
                            : "border-slate-200 dark:border-slate-700"
                        }`}
                      >
                        {m}
                      </button>
                    ))}
                  </div>
                </div>
              )}
            </>
          )}

          {form.ai_provider === "lmstudio" && (
            <div>
              <label className="mb-1 block text-xs font-medium">URL serveur LM Studio</label>
              <Input
                value={form.lmstudio_url || ""}
                onChange={(e) => setForm({ ...form, lmstudio_url: e.target.value })}
              />
            </div>
          )}

          {form.ai_provider === "groq" && (
            <>
              <div>
                <label className="mb-1 block text-xs font-medium">
                  Clé API Groq gratuite (console.groq.com, optionnelle si définie sur serveur)
                </label>
                <Input
                  type="password"
                  placeholder="gsk_..."
                  value={form.groq_api_key || ""}
                  onChange={(e) => setForm({ ...form, groq_api_key: e.target.value })}
                />
              </div>
              <div className="flex flex-wrap items-end gap-2">
                {(health?.providers?.groq?.models?.length
                  ? health.providers.groq.models
                  : ["llama-3.3-70b-versatile", "llama-3.1-8b-instant", "qwen/qwen3-32b"]
                ).map((m) => (
                  <button
                    key={m}
                    type="button"
                    onClick={() => setForm({ ...form, ai_model: m })}
                    className={`rounded-lg border px-2.5 py-1.5 text-xs ${
                      form.ai_model === m
                        ? "border-[#6D5DFC] bg-[#6D5DFC]/10 text-[#6D5DFC]"
                        : "border-slate-200 dark:border-slate-700"
                    }`}
                  >
                    {m}
                  </button>
                ))}
              </div>
            </>
          )}

          {form.ai_provider === "gemini" && (
            <>
              <div>
                <label className="mb-1 block text-xs font-medium">
                  Clé API Google AI Studio (optionnelle si définie sur le serveur)
                </label>
                <Input
                  type="password"
                  placeholder="AIza..."
                  value={form.gemini_api_key || ""}
                  onChange={(e) => setForm({ ...form, gemini_api_key: e.target.value })}
                />
              </div>
              <div className="flex flex-wrap items-end gap-2">
                {["gemini-2.5-flash", "gemini-2.5-flash-lite", "gemini-2.0-flash"].map((m) => (
                  <button
                    key={m}
                    type="button"
                    onClick={() => setForm({ ...form, ai_model: m })}
                    className={`rounded-lg border px-2.5 py-1.5 text-xs ${
                      form.ai_model === m
                        ? "border-[#6D5DFC] bg-[#6D5DFC]/10 text-[#6D5DFC]"
                        : "border-slate-200 dark:border-slate-700"
                    }`}
                  >
                    {m}
                  </button>
                ))}
              </div>
            </>
          )}
        </div>
      </Card>

      {/* Preferences & OCR */}
      <Card className="space-y-4">
        <h2 className="text-base font-semibold">Préférences, Langue & OCR</h2>
        <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
          <div>
            <label className="mb-1 block text-xs font-medium">Thème</label>
            <Select
              value={form.theme || "light"}
              onChange={(e) => setForm({ ...form, theme: e.target.value as any })}
            >
              <option value="light">Mode clair</option>
              <option value="dark">Mode sombre</option>
            </Select>
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium">Langue</label>
            <Select
              value={form.language || "fr"}
              onChange={(e) => setForm({ ...form, language: e.target.value as any })}
            >
              <option value="fr">Français</option>
              <option value="en">English</option>
            </Select>
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium">Difficulté par défaut</label>
            <Select
              value={form.default_difficulty || "moyen"}
              onChange={(e) => setForm({ ...form, default_difficulty: e.target.value as any })}
            >
              <option value="facile">Facile</option>
              <option value="moyen">Moyen</option>
              <option value="difficile">Difficile</option>
            </Select>
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium">Langues OCR (Tesseract)</label>
            <Input
              value={form.ocr_languages || "fra+eng"}
              onChange={(e) => setForm({ ...form, ocr_languages: e.target.value })}
            />
          </div>
          <div className="flex items-center gap-2 pt-5">
            <input
              type="checkbox"
              checked={Boolean(form.ocr_enabled)}
              onChange={(e) => setForm({ ...form, ocr_enabled: e.target.checked })}
            />
            <span className="text-sm">Activer l'OCR automatique</span>
          </div>
        </div>

        <div className="flex items-center gap-3 pt-2">
          <Button onClick={() => saveMutation.mutate()} disabled={saveMutation.isPending}>
            <Save className="h-4 w-4" /> Enregistrer les paramètres
          </Button>
          {statusMsg && <span className="text-xs font-medium text-[#14B8A6]">{statusMsg}</span>}
        </div>
      </Card>

      {/* Backup & Data */}
      <Card className="space-y-3">
        <h2 className="text-base font-semibold">Sauvegarde locale & Données</h2>
        <div className="flex flex-wrap gap-3">
          <form action={apiUrl("/backup")} method="post">
            <Button type="submit" variant="outline">
              <Download className="h-4 w-4" /> Exporter une sauvegarde complète (.zip)
            </Button>
          </form>
          <label className="cursor-pointer">
            <input
              type="file"
              accept=".zip"
              className="hidden"
              onChange={(e) => {
                if (e.target.files?.[0]) restoreMutation.mutate(e.target.files[0]);
              }}
            />
            <span className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-2 text-sm font-medium hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-800">
              <Upload className="h-4 w-4" /> Restaurer une sauvegarde
            </span>
          </label>
          <Button
            variant="danger"
            onClick={() => {
              if (window.confirm("Supprimer toutes les données locales ?")) {
                resetMutation.mutate();
              }
            }}
          >
            <Trash2 className="h-4 w-4" /> Réinitialiser les données
          </Button>
        </div>
      </Card>
    </div>
  );
}
