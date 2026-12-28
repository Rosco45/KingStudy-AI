export type Language = "fr" | "en";

const translations = {
  fr: {
    nav: {
      dashboard: "Tableau de bord",
      courses: "Mes cours",
      subjects: "Mes matières",
      flashcards: "Flashcards",
      quizzes: "QCM & Exercices",
      summaries: "Résumés",
      exams: "Examens blancs",
      assistant: "Assistant IA",
      statistics: "Statistiques",
      settings: "Paramètres",
    },
    common: {
      loading: "Chargement...",
      cancel: "Annuler",
      save: "Enregistrer",
      delete: "Supprimer",
      exportPdf: "Exporter PDF",
      exportJson: "Exporter JSON",
      exportCsv: "Exporter CSV",
      aiNotReadyTitle: "Moteur IA local non configuré ou inactif",
      aiNotReadyDesc:
        "L'importation et la lecture de vos cours restent 100% disponibles. Pour activer la génération intelligente, configurez llama.cpp (GGUF), Ollama ou LM Studio dans les Paramètres.",
      goToSettings: "Configurer l'IA",
    },
  },
  en: {
    nav: {
      dashboard: "Dashboard",
      courses: "My Courses",
      subjects: "Subjects",
      flashcards: "Flashcards",
      quizzes: "Quizzes & Exercises",
      summaries: "Summaries",
      exams: "Mock Exams",
      assistant: "AI Assistant",
      statistics: "Statistics",
      settings: "Settings",
    },
    common: {
      loading: "Loading...",
      cancel: "Cancel",
      save: "Save",
      delete: "Delete",
      exportPdf: "Export PDF",
      exportJson: "Export JSON",
      exportCsv: "Export CSV",
      aiNotReadyTitle: "Local AI engine not configured or inactive",
      aiNotReadyDesc:
        "Importing and reading your courses remains 100% available. To enable smart generation, configure llama.cpp (GGUF), Ollama, or LM Studio in Settings.",
      goToSettings: "Configure AI",
    },
  },
} as const;

export function t(lang: Language) {
  return translations[lang] || translations.fr;
}
