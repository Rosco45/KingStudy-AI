import { useState } from "react";
import { useSearchParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Check,
  Download,
  Loader2,
  Plus,
  RotateCw,
  Shuffle,
  Sparkles,
  Trash2,
  X,
} from "lucide-react";
import {
  api,
  apiUrl,
  extractApiError,
  type DocumentItem,
  type FlashcardDeckItem,
  type FlashcardItem,
} from "@/lib/api";
import { newTaskId } from "@/lib/utils";
import { Badge, Button, Card, Input, Select } from "@/components/ui/primitives";

export function FlashcardsPage() {
  const queryClient = useQueryClient();
  const [searchParams] = useSearchParams();

  const [docId, setDocId] = useState(searchParams.get("doc") || "");
  const [count, setCount] = useState(10);
  const [difficulty, setDifficulty] = useState<"facile" | "moyen" | "difficile">("moyen");
  const [error, setError] = useState("");
  const [activeTaskId, setActiveTaskId] = useState<string | null>(null);

  const [selectedDeckId, setSelectedDeckId] = useState<number | null>(null);
  const [cardIndex, setCardIndex] = useState(0);
  const [flipped, setFlipped] = useState(false);
  const [shuffledCards, setShuffledCards] = useState<FlashcardItem[] | null>(null);

  // Manual card add
  const [newFront, setNewFront] = useState("");
  const [newBack, setNewBack] = useState("");

  const { data: docs = [] } = useQuery<DocumentItem[]>({
    queryKey: ["documents"],
    queryFn: async () => (await api.get("/documents")).data,
  });

  const { data: decks = [] } = useQuery<FlashcardDeckItem[]>({
    queryKey: ["flashcards"],
    queryFn: async () => (await api.get("/flashcards")).data,
  });

  const analyzedDocs = docs.filter((d) => d.analysis_status === "completed");
  const activeDeck = decks.find((d) => d.id === selectedDeckId) || decks[0] || null;
  const displayCards = shuffledCards || activeDeck?.cards || [];
  const currentCard = displayCards[cardIndex] || null;

  const generateMutation = useMutation({
    mutationFn: async () => {
      setError("");
      const tid = newTaskId();
      setActiveTaskId(tid);
      return (
        await api.post("/flashcards/generate", {
          document_id: Number(docId),
          count,
          difficulty,
          task_id: tid,
        })
      ).data;
    },
    onSuccess: (deck: FlashcardDeckItem) => {
      setActiveTaskId(null);
      setSelectedDeckId(deck.id);
      setCardIndex(0);
      setFlipped(false);
      setShuffledCards(null);
      queryClient.invalidateQueries({ queryKey: ["flashcards"] });
      queryClient.invalidateQueries({ queryKey: ["statistics"] });
    },
    onError: (err) => {
      setActiveTaskId(null);
      setError(extractApiError(err));
    },
  });

  const reviewMutation = useMutation({
    mutationFn: async ({ id, quality }: { id: number; quality: number }) =>
      (await api.post(`/flashcards/cards/${id}/review`, { quality })).data,
    onSuccess: () => {
      setFlipped(false);
      setCardIndex((prev) => (prev + 1 < displayCards.length ? prev + 1 : 0));
      queryClient.invalidateQueries({ queryKey: ["flashcards"] });
      queryClient.invalidateQueries({ queryKey: ["statistics"] });
    },
  });

  const addCardMutation = useMutation({
    mutationFn: async () =>
      (
        await api.post("/flashcards/cards", {
          deck_id: activeDeck!.id,
          front: newFront,
          back: newBack,
        })
      ).data,
    onSuccess: () => {
      setNewFront("");
      setNewBack("");
      setShuffledCards(null);
      queryClient.invalidateQueries({ queryKey: ["flashcards"] });
    },
  });

  const deleteCardMutation = useMutation({
    mutationFn: async (id: number) => (await api.delete(`/flashcards/cards/${id}`)).data,
    onSuccess: () => {
      setCardIndex(0);
      setShuffledCards(null);
      queryClient.invalidateQueries({ queryKey: ["flashcards"] });
    },
  });

  const handleShuffle = () => {
    if (!activeDeck) return;
    const copy = [...activeDeck.cards].sort(() => Math.random() - 0.5);
    setShuffledCards(copy);
    setCardIndex(0);
    setFlipped(false);
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Flashcards & Répétition Espacée (SM-2)</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Générez des cartes mémoire interactives depuis vos cours et révisez selon l'algorithme SM-2.
        </p>
      </div>

      {/* Generator Bar */}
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
          <Input
            type="number"
            min={1}
            max={40}
            className="w-24"
            value={count}
            onChange={(e) => setCount(Number(e.target.value))}
          />
          <Select
            className="w-36"
            value={difficulty}
            onChange={(e) => setDifficulty(e.target.value as "facile" | "moyen" | "difficile")}
          >
            <option value="facile">Facile</option>
            <option value="moyen">Moyen</option>
            <option value="difficile">Difficile</option>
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
            <Button
              variant="danger"
              size="sm"
              onClick={() => api.post(`/ai/cancel/${activeTaskId}`)}
            >
              <X className="h-4 w-4" /> Annuler
            </Button>
          )}
        </div>
        {error && <p className="mt-2 text-xs text-red-500">{error}</p>}
      </Card>

      {/* Deck Selector + Interactive Flip Card */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <Card className="space-y-2">
          <h2 className="font-semibold">Paquets ({decks.length})</h2>
          {decks.map((d) => (
            <button
              key={d.id}
              onClick={() => {
                setSelectedDeckId(d.id);
                setCardIndex(0);
                setFlipped(false);
                setShuffledCards(null);
              }}
              className={`flex w-full items-center justify-between rounded-xl px-3 py-2.5 text-left text-sm transition-all ${
                activeDeck?.id === d.id
                  ? "bg-[#6D5DFC]/10 font-semibold text-[#6D5DFC]"
                  : "hover:bg-slate-100 dark:hover:bg-slate-800"
              }`}
            >
              <span className="truncate">{d.title}</span>
              <Badge variant="default">{d.cards.length}</Badge>
            </button>
          ))}
        </Card>

        <div className="space-y-4 lg:col-span-2">
          {activeDeck && currentCard ? (
            <>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <Badge variant="primary">
                    Carte {cardIndex + 1} / {displayCards.length}
                  </Badge>
                  {currentCard.source_page && (
                    <Badge variant="accent">Page {currentCard.source_page}</Badge>
                  )}
                  {currentCard.mastered && (
                    <Badge variant="success">
                      <Check className="h-3 w-3" /> Maîtrisée
                    </Badge>
                  )}
                </div>
                <div className="flex gap-2">
                  <Button size="sm" variant="outline" onClick={handleShuffle}>
                    <Shuffle className="h-3.5 w-3.5" /> Mélanger
                  </Button>
                  <a href={apiUrl(`/flashcards/decks/${activeDeck.id}/export?format=csv&anki=true`)}>
                    <Button size="sm" variant="outline">
                      <Download className="h-3.5 w-3.5" /> Anki CSV
                    </Button>
                  </a>
                  <Button
                    size="sm"
                    variant="ghost"
                    className="text-red-500"
                    onClick={() => deleteCardMutation.mutate(currentCard.id)}
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </Button>
                </div>
              </div>

              {/* 3D Flip Card */}
              <div
                onClick={() => setFlipped(!flipped)}
                className="perspective-1000 h-64 cursor-pointer select-none"
              >
                <div
                  className={`transform-style-3d relative h-full w-full transition-transform duration-500 ${
                    flipped ? "rotate-y-180" : ""
                  }`}
                >
                  {/* Front */}
                  <Card className="backface-hidden absolute inset-0 flex flex-col items-center justify-center p-8 text-center">
                    <Badge variant="primary" className="mb-3 animate-pulse">
                      Recto — Cliquez pour retourner
                    </Badge>
                    <p className="text-lg font-semibold">{currentCard.front}</p>
                  </Card>

                  {/* Back */}
                  <Card className="backface-hidden rotate-y-180 absolute inset-0 flex flex-col items-center justify-center border-[#14B8A6]/40 bg-teal-50/40 p-8 text-center dark:bg-teal-950/20">
                    <Badge variant="accent" className="mb-3">
                      <RotateCw className="h-3 w-3" /> Réponse
                    </Badge>
                    <p className="text-base leading-relaxed">{currentCard.back}</p>
                  </Card>
                </div>
              </div>

              {/* SM-2 Rating Controls */}
              <div className="flex flex-wrap items-center justify-center gap-2">
                <Button
                  size="sm"
                  variant="danger"
                  onClick={() => reviewMutation.mutate({ id: currentCard.id, quality: 1 })}
                >
                  À revoir (1j)
                </Button>
                <Button
                  size="sm"
                  variant="outline"
                  onClick={() => reviewMutation.mutate({ id: currentCard.id, quality: 3 })}
                >
                  Difficile
                </Button>
                <Button
                  size="sm"
                  variant="secondary"
                  onClick={() => reviewMutation.mutate({ id: currentCard.id, quality: 4 })}
                >
                  Bien
                </Button>
                <Button
                  size="sm"
                  className="bg-[#22C55E] hover:bg-emerald-600"
                  onClick={() => reviewMutation.mutate({ id: currentCard.id, quality: 5 })}
                >
                  Facile (Maîtrisée)
                </Button>
              </div>

              {/* Add Manual Card */}
              <Card>
                <h3 className="mb-2 text-sm font-semibold">Ajouter une carte manuellement</h3>
                <div className="flex flex-wrap gap-2">
                  <Input
                    className="flex-1 min-w-[160px]"
                    placeholder="Question (recto)"
                    value={newFront}
                    onChange={(e) => setNewFront(e.target.value)}
                  />
                  <Input
                    className="flex-1 min-w-[160px]"
                    placeholder="Réponse (verso)"
                    value={newBack}
                    onChange={(e) => setNewBack(e.target.value)}
                  />
                  <Button
                    size="sm"
                    onClick={() => addCardMutation.mutate()}
                    disabled={!newFront.trim() || !newBack.trim()}
                  >
                    <Plus className="h-4 w-4" /> Ajouter
                  </Button>
                </div>
              </Card>
            </>
          ) : (
            <Card className="py-16 text-center text-sm text-slate-500">
              Sélectionnez ou générez un paquet de flashcards pour commencer la révision.
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
