import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, Lock, Menu, Moon, Sparkles, Sun } from "lucide-react";
import {
  api,
  extractApiError,
  getAccessToken,
  setAccessToken,
  type AppSettings,
  type HealthResponse,
} from "@/lib/api";
import { useAppStore } from "@/store/useAppStore";
import { t } from "@/lib/i18n";
import { Sidebar } from "./Sidebar";
import { Button, Card, Input } from "@/components/ui/primitives";

export function AppLayout({ children }: { children: React.ReactNode }) {
  const queryClient = useQueryClient();
  const { theme, language, setTheme, setLanguage, toggleSidebar, setMobileMenuOpen, mobileMenuOpen } =
    useAppStore();
  const labels = t(language);

  const [passwordInput, setPasswordInput] = useState("");
  const [authError, setAuthError] = useState("");
  const [tokenState, setTokenState] = useState(() => getAccessToken());

  const { data: authStatus } = useQuery<{ auth_required: boolean }>({
    queryKey: ["auth-status"],
    queryFn: async () => (await api.get("/auth/status")).data,
  });

  const needsLogin = Boolean(authStatus?.auth_required && !tokenState);

  const { data: health } = useQuery<HealthResponse>({
    queryKey: ["health"],
    enabled: !needsLogin,
    queryFn: async () => (await api.get("/health")).data,
    refetchInterval: 15000,
  });

  const { data: settings } = useQuery<AppSettings>({
    queryKey: ["settings"],
    enabled: !needsLogin,
    queryFn: async () => (await api.get("/settings")).data,
  });

  useEffect(() => {
    if (settings) {
      setTheme(settings.theme, false);
      setLanguage(settings.language, false);
    }
  }, [settings, setTheme, setLanguage]);

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setAuthError("");
    try {
      const res = await api.post("/auth/login", { password: passwordInput });
      setAccessToken(res.data.token);
      setTokenState(res.data.token);
      setPasswordInput("");
      queryClient.invalidateQueries();
    } catch (err) {
      setAuthError(extractApiError(err));
    }
  };

  if (needsLogin) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#F8FAFC] p-4 dark:bg-[#0F172A]">
        <Card className="w-full max-w-md space-y-5 p-8">
          <div className="flex items-center gap-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-gradient-to-br from-[#6D5DFC] to-[#2563EB] text-white">
              <Sparkles className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-xl font-bold">KingStudy AI</h1>
              <p className="text-xs text-slate-500">Accès privé protégé</p>
            </div>
          </div>
          <form onSubmit={handleLogin} className="space-y-3">
            <label className="block text-xs font-medium text-slate-600 dark:text-slate-300">
              Code d'accès
            </label>
            <div className="relative">
              <Lock className="absolute left-3.5 top-2.5 h-4 w-4 text-slate-400" />
              <Input
                type="password"
                className="pl-10"
                placeholder="Entrez votre code d'accès..."
                value={passwordInput}
                onChange={(e) => setPasswordInput(e.target.value)}
              />
            </div>
            {authError && <p className="text-xs text-red-500">{authError}</p>}
            <Button type="submit" className="w-full" disabled={!passwordInput.trim()}>
              Se connecter
            </Button>
          </form>
        </Card>
      </div>
    );
  }

  return (
    <div className="flex min-h-screen overflow-x-hidden bg-[#F8FAFC] text-slate-900 dark:bg-[#0F172A] dark:text-slate-100">
      <Sidebar health={health} />

      <div className="flex min-w-0 flex-1 flex-col">
        {/* Topbar */}
        <header className="sticky top-0 z-20 flex h-16 items-center justify-between border-b border-slate-200/80 bg-white/85 px-4 backdrop-blur sm:px-6 dark:border-slate-800 dark:bg-slate-900/85">
          <div className="flex items-center gap-3 min-w-0">
            <button
              onClick={() => {
                if (window.innerWidth < 768) {
                  setMobileMenuOpen(!mobileMenuOpen);
                } else {
                  toggleSidebar();
                }
              }}
              className="rounded-xl p-2 text-slate-500 hover:bg-slate-100 dark:hover:bg-slate-800"
              aria-label="Toggle menu"
            >
              <Menu className="h-5 w-5" />
            </button>
            <span className="truncate text-sm font-bold text-slate-900 md:hidden dark:text-white">
              KingStudy AI
            </span>
            <span className="hidden text-sm font-medium text-slate-500 md:inline dark:text-slate-400">
              Plateforme d'analyse de cours & révision interactive
            </span>
          </div>

          <div className="flex items-center gap-2">
            <Button
              variant="ghost"
              size="sm"
              onClick={() => setLanguage(language === "fr" ? "en" : "fr")}
            >
              {language.toUpperCase()}
            </Button>
            <Button
              variant="ghost"
              size="sm"
              onClick={() => setTheme(theme === "light" ? "dark" : "light")}
              aria-label="Toggle theme"
            >
              {theme === "light" ? <Moon className="h-4 w-4" /> : <Sun className="h-4 w-4" />}
            </Button>
          </div>
        </header>

        {/* AI Warning Banner when AI is not ready */}
        {health && !health.ai_ready && (
          <div className="mx-6 mt-4 flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-amber-300/70 bg-amber-50 px-4 py-3 text-sm text-amber-900 dark:border-amber-700/50 dark:bg-amber-950/40 dark:text-amber-200">
            <div className="flex items-center gap-3">
              <AlertTriangle className="h-5 w-5 shrink-0 text-[#F59E0B]" />
              <div>
                <span className="font-semibold">{labels.common.aiNotReadyTitle} — </span>
                <span className="text-xs sm:text-sm">{labels.common.aiNotReadyDesc}</span>
              </div>
            </div>
            <Link to="/settings">
              <Button size="sm" variant="outline">
                {labels.common.goToSettings}
              </Button>
            </Link>
          </div>
        )}

        <main className="flex-1 p-4 sm:p-6">{children}</main>
      </div>
    </div>
  );
}
