import { NavLink } from "react-router-dom";
import {
  BarChart3,
  BookOpen,
  Bot,
  CheckSquare,
  FileText,
  FolderKanban,
  GraduationCap,
  Layers,
  LayoutDashboard,
  Settings,
  Sparkles,
  X,
} from "lucide-react";
import { useAppStore } from "@/store/useAppStore";
import { t } from "@/lib/i18n";
import { cn } from "@/lib/utils";
import type { HealthResponse } from "@/lib/api";

export function Sidebar({ health }: { health?: HealthResponse }) {
  const { language, sidebarOpen, mobileMenuOpen, setMobileMenuOpen } = useAppStore();
  const labels = t(language).nav;

  const links = [
    { to: "/", label: labels.dashboard, icon: LayoutDashboard },
    { to: "/courses", label: labels.courses, icon: BookOpen },
    { to: "/subjects", label: labels.subjects, icon: FolderKanban },
    { to: "/flashcards", label: labels.flashcards, icon: Layers },
    { to: "/quizzes", label: labels.quizzes, icon: CheckSquare },
    { to: "/summaries", label: labels.summaries, icon: FileText },
    { to: "/exams", label: labels.exams, icon: GraduationCap },
    { to: "/assistant", label: labels.assistant, icon: Bot },
    { to: "/statistics", label: labels.statistics, icon: BarChart3 },
    { to: "/settings", label: labels.settings, icon: Settings },
  ];

  const showLabels = sidebarOpen || mobileMenuOpen;

  return (
    <>
      {/* Mobile backdrop */}
      {mobileMenuOpen && (
        <div
          className="fixed inset-0 z-30 bg-black/40 backdrop-blur-[1px] md:hidden"
          onClick={() => setMobileMenuOpen(false)}
        />
      )}

      <aside
        className={cn(
          "fixed inset-y-0 left-0 z-40 flex flex-col border-r border-slate-200/80 bg-white transition-all duration-200 dark:border-slate-800 dark:bg-slate-900 md:static md:translate-x-0",
          mobileMenuOpen ? "translate-x-0 w-64" : "-translate-x-full md:translate-x-0",
          sidebarOpen ? "md:w-64" : "md:w-20"
        )}
      >
        {/* Brand */}
        <div className="flex h-16 items-center justify-between gap-3 border-b border-slate-200/80 px-4 dark:border-slate-800">
          <div className="flex items-center gap-3 overflow-hidden">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-[#6D5DFC] to-[#2563EB] text-white shadow-md shadow-[#6D5DFC]/25">
              <Sparkles className="h-5 w-5" />
            </div>
            {showLabels && (
              <div className="overflow-hidden">
                <div className="truncate text-base font-bold tracking-tight text-slate-900 dark:text-white">
                  KingStudy AI
                </div>
                <div className="truncate text-[11px] font-medium text-[#14B8A6]">
                  100% Local & Privé
                </div>
              </div>
            )}
          </div>
          <button
            onClick={() => setMobileMenuOpen(false)}
            className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100 md:hidden dark:hover:bg-slate-800"
            aria-label="Fermer le menu"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Navigation */}
        <nav className="flex-1 space-y-1 overflow-y-auto p-3">
          {links.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === "/"}
                onClick={() => setMobileMenuOpen(false)}
                className={({ isActive }) =>
                  cn(
                    "flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-all",
                    isActive
                      ? "bg-[#6D5DFC]/10 text-[#6D5DFC] dark:bg-[#6D5DFC]/20 dark:text-indigo-300"
                      : "text-slate-600 hover:bg-slate-100 hover:text-slate-900 dark:text-slate-400 dark:hover:bg-slate-800 dark:hover:text-slate-100"
                  )
                }
              >
                <Icon className="h-5 w-5 shrink-0" />
                {showLabels && <span className="truncate">{item.label}</span>}
              </NavLink>
            );
          })}
        </nav>

        {/* AI Status Footer */}
        <div className="border-t border-slate-200/80 p-3 dark:border-slate-800">
          <div className="flex items-center gap-2.5 rounded-xl bg-slate-50 px-3 py-2 dark:bg-slate-800/60">
            <span
              className={cn(
                "h-2.5 w-2.5 shrink-0 rounded-full",
                health?.ai_ready ? "bg-[#22C55E]" : "bg-[#F59E0B]"
              )}
            />
            {showLabels && (
              <div className="min-w-0 flex-1">
                <div className="truncate text-xs font-semibold text-slate-700 dark:text-slate-200">
                  {health?.active_provider?.toUpperCase() || "IA Locale"}
                </div>
                <div className="truncate text-[11px] text-slate-500 dark:text-slate-400">
                  {health?.ai_ready ? "Moteur prêt" : "Configuration requise"}
                </div>
              </div>
            )}
          </div>
        </div>
      </aside>
    </>
  );
}
