import { create } from "zustand";
import { api } from "@/lib/api";
import type { Language } from "@/lib/i18n";

interface AppState {
  theme: "light" | "dark";
  language: Language;
  sidebarOpen: boolean;
  mobileMenuOpen: boolean;
  setTheme: (theme: "light" | "dark", persist?: boolean) => void;
  setLanguage: (lang: Language, persist?: boolean) => void;
  toggleSidebar: () => void;
  setMobileMenuOpen: (open: boolean) => void;
}

function applyThemeClass(theme: "light" | "dark") {
  if (typeof document !== "undefined") {
    document.documentElement.classList.toggle("dark", theme === "dark");
  }
}

export const useAppStore = create<AppState>((set) => ({
  theme: "light",
  language: "fr",
  sidebarOpen: true,
  mobileMenuOpen: false,
  setTheme: (theme, persist = true) => {
    applyThemeClass(theme);
    set({ theme });
    if (persist) {
      api.put("/settings", { theme }).catch(() => {});
    }
  },
  setLanguage: (language, persist = true) => {
    set({ language });
    if (persist) {
      api.put("/settings", { language }).catch(() => {});
    }
  },
  toggleSidebar: () => set((s) => ({ sidebarOpen: !s.sidebarOpen })),
  setMobileMenuOpen: (mobileMenuOpen) => set({ mobileMenuOpen }),
}));
