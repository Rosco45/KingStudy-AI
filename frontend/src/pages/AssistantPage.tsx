import { useState } from "react";
import { useSearchParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bot, Loader2, Send, Trash2, X } from "lucide-react";
import { api, extractApiError, type DocumentItem } from "@/lib/api";
import { newTaskId } from "@/lib/utils";
import { Badge, Button, Card, Input } from "@/components/ui/primitives";
import { MarkdownRenderer } from "@/components/MarkdownRenderer";

interface ChatMessage {
  id: number;
  role: "user" | "assistant";
  content: string;
  citations: { document_id: number; filename: string; page_number: number; excerpt: string }[];
}

interface ConversationItem {
  id: number;
  title: string;
  document_ids: number[];
}

const SUGGESTIONS = [
  "Explique-moi ce chapitre simplement.",
  "Quelles sont les notions importantes ?",
  "Donne-moi un exemple concret.",
  "Prépare-moi pour un examen sur ce cours.",
];

export function AssistantPage() {
  const queryClient = useQueryClient();
  const [searchParams] = useSearchParams();
  const initialDoc = searchParams.get("doc") ? [Number(searchParams.get("doc"))] : [];

  const [selectedDocs, setSelectedDocs] = useState<number[]>(initialDoc);
  const [activeConvId, setActiveConvId] = useState<number | null>(null);
  const [input, setInput] = useState("");
  const [error, setError] = useState("");
  const [activeTaskId, setActiveTaskId] = useState<string | null>(null);

  const { data: docs = [] } = useQuery<DocumentItem[]>({
    queryKey: ["documents"],
    queryFn: async () => (await api.get("/documents")).data,
  });

  const { data: conversations = [] } = useQuery<ConversationItem[]>({
    queryKey: ["conversations"],
    queryFn: async () => (await api.get("/chat/conversations")).data,
  });

  const { data: messages = [] } = useQuery<ChatMessage[]>({
    queryKey: ["messages", activeConvId],
    enabled: activeConvId !== null,
    queryFn: async () => (await api.get(`/chat/conversations/${activeConvId}/messages`)).data,
  });

  const analyzedDocs = docs.filter((d) => d.analysis_status === "completed");

  const sendMutation = useMutation({
    mutationFn: async (msgText: string) => {
      setError("");
      const tid = newTaskId();
      setActiveTaskId(tid);
      return (
        await api.post("/chat", {
          conversation_id: activeConvId,
          document_ids: selectedDocs,
          message: msgText,
          task_id: tid,
        })
      ).data;
    },
    onSuccess: (res) => {
      setActiveTaskId(null);
      setInput("");
      setActiveConvId(res.conversation_id);
      queryClient.invalidateQueries({ queryKey: ["conversations"] });
      queryClient.invalidateQueries({ queryKey: ["messages", res.conversation_id] });
    },
    onError: (err) => {
      setActiveTaskId(null);
      setError(extractApiError(err));
    },
  });

  const deleteConvMutation = useMutation({
    mutationFn: async (id: number) => (await api.delete(`/chat/conversations/${id}`)).data,
    onSuccess: () => {
      setActiveConvId(null);
      queryClient.invalidateQueries({ queryKey: ["conversations"] });
    },
  });

  const toggleDoc = (id: number) => {
    setSelectedDocs((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]
    );
  };

  return (
    <div className="flex min-h-[calc(100vh-8rem)] flex-col gap-4 lg:h-[calc(100vh-8rem)]">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Assistant pédagogique RAG</h1>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Posez vos questions : seuls les passages pertinents de vos cours sont envoyés à l'IA locale avec citations de pages.
          </p>
        </div>
        <Button
          size="sm"
          variant="outline"
          onClick={() => {
            setActiveConvId(null);
          }}
        >
          Nouvelle discussion
        </Button>
      </div>

      {/* Document selector */}
      <div className="flex flex-wrap items-center gap-2">
        <span className="text-xs font-semibold text-slate-500">Cours sélectionnés :</span>
        {analyzedDocs.map((d) => (
          <button
            key={d.id}
            onClick={() => toggleDoc(d.id)}
            className={`rounded-xl border px-3 py-1 text-xs font-medium transition-all ${
              selectedDocs.includes(d.id)
                ? "border-[#6D5DFC] bg-[#6D5DFC]/10 text-[#6D5DFC]"
                : "border-slate-200 dark:border-slate-700"
            }`}
          >
            {d.original_filename}
          </button>
        ))}
      </div>

      <div className="grid min-h-0 flex-1 grid-cols-1 gap-4 lg:grid-cols-4">
        {/* Conversations sidebar */}
        <Card className="max-h-40 overflow-y-auto space-y-2 lg:max-h-none">
          <div className="text-xs font-semibold text-slate-500">Historique</div>
          {conversations.map((c) => (
            <div key={c.id} className="flex items-center gap-1">
              <button
                onClick={() => {
                  setActiveConvId(c.id);
                  setSelectedDocs(c.document_ids);
                }}
                className={`flex-1 truncate rounded-xl px-3 py-2 text-left text-xs ${
                  activeConvId === c.id
                    ? "bg-[#6D5DFC]/10 font-semibold text-[#6D5DFC]"
                    : "hover:bg-slate-100 dark:hover:bg-slate-800"
                }`}
              >
                {c.title}
              </button>
              <button
                onClick={() => deleteConvMutation.mutate(c.id)}
                className="p-1 text-slate-400 hover:text-red-500"
              >
                <Trash2 className="h-3.5 w-3.5" />
              </button>
            </div>
          ))}
        </Card>

        {/* Chat area */}
        <Card className="flex min-h-0 flex-col justify-between lg:col-span-3">
          <div className="flex-1 space-y-4 overflow-y-auto pr-2">
            {messages.length === 0 ? (
              <div className="flex h-full flex-col items-center justify-center gap-4 text-center">
                <Bot className="h-10 w-10 text-[#6D5DFC]" />
                <p className="text-sm text-slate-500">
                  Sélectionnez un ou plusieurs cours ci-dessus puis posez votre question.
                </p>
                <div className="flex flex-wrap justify-center gap-2">
                  {SUGGESTIONS.map((s) => (
                    <button
                      key={s}
                      onClick={() => setInput(s)}
                      className="rounded-xl border border-slate-200 px-3 py-1.5 text-xs hover:bg-slate-50 dark:border-slate-700 dark:hover:bg-slate-800"
                    >
                      {s}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              messages.map((m) => (
                <div
                  key={m.id}
                  className={`flex flex-col gap-2 rounded-2xl p-4 ${
                    m.role === "user"
                      ? "ml-auto max-w-[80%] bg-[#6D5DFC] text-white"
                      : "mr-auto max-w-[90%] bg-slate-50 dark:bg-slate-800/70"
                  }`}
                >
                  {m.role === "user" ? (
                    <p className="text-sm">{m.content}</p>
                  ) : (
                    <>
                      <MarkdownRenderer content={m.content} />
                      {m.citations?.length > 0 && (
                        <div className="flex flex-wrap gap-1.5 border-t border-slate-200 pt-2 dark:border-slate-700">
                          {m.citations.map((cit, i) => (
                            <Badge key={i} variant="accent">
                              {cit.filename} — p. {cit.page_number}
                            </Badge>
                          ))}
                        </div>
                      )}
                    </>
                  )}
                </div>
              ))
            )}
          </div>

          <div className="mt-4 space-y-2 border-t border-slate-100 pt-3 dark:border-slate-800">
            {error && <p className="text-xs text-red-500">{error}</p>}
            <form
              onSubmit={(e) => {
                e.preventDefault();
                if (input.trim() && !sendMutation.isPending) {
                  sendMutation.mutate(input.trim());
                }
              }}
              className="flex gap-2"
            >
              <Input
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="Posez une question sur vos cours..."
              />
              <Button type="submit" disabled={!input.trim() || sendMutation.isPending}>
                {sendMutation.isPending ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Send className="h-4 w-4" />
                )}
              </Button>
              {sendMutation.isPending && activeTaskId && (
                <Button
                  type="button"
                  variant="danger"
                  onClick={() => api.post(`/ai/cancel/${activeTaskId}`)}
                >
                  <X className="h-4 w-4" />
                </Button>
              )}
            </form>
          </div>
        </Card>
      </div>
    </div>
  );
}
