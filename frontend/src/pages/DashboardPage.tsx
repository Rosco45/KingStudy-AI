import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import {
  BookOpen,
  Bot,
  CheckCircle2,
  Clock,
  FileUp,
  FolderKanban,
  Layers,
  Sparkles,
  Target,
  TrendingUp,
} from "lucide-react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api, type DashboardStats } from "@/lib/api";
import { formatDuration } from "@/lib/utils";
import { Badge, Button, Card } from "@/components/ui/primitives";

export function DashboardPage() {
  const { data: stats, isLoading } = useQuery<DashboardStats>({
    queryKey: ["statistics"],
    queryFn: async () => (await api.get("/statistics")).data,
  });

  return (
    <div className="space-y-6">
      {/* Motivational Hero Banner */}
      <div className="relative overflow-hidden rounded-3xl bg-gradient-to-r from-[#6D5DFC] via-[#4F56F1] to-[#2563EB] p-6 text-white shadow-lg shadow-[#6D5DFC]/20">
        <div className="flex flex-col justify-between gap-4 md:flex-row md:items-center">
          <div className="space-y-2">
            <div className="inline-flex items-center gap-2 rounded-full bg-white/15 px-3 py-1 text-xs font-medium backdrop-blur">
              <Sparkles className="h-3.5 w-3.5" />
              Votre espace d'étude local et intelligent
            </div>
            <h1 className="text-2xl font-bold tracking-tight sm:text-3xl">
              Bienvenue sur KingStudy AI
            </h1>
            <p className="max-w-2xl text-sm text-indigo-100">
              Transformez vos cours PDF, Word et texte en QCM ciblés, flashcards à répétition espacée et fiches de révision — sans quitter votre ordinateur.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Link to="/courses">
              <Button className="bg-white text-[#6D5DFC] hover:bg-indigo-50">
                <FileUp className="h-4 w-4" />
                Importer un cours
              </Button>
            </Link>
            <Link to="/assistant">
              <Button className="bg-white/15 text-white hover:bg-white/25">
                <Bot className="h-4 w-4" />
                Assistant IA
              </Button>
            </Link>
          </div>
        </div>
      </div>

      {/* KPI Grid */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
        <KpiCard
          icon={<BookOpen className="h-5 w-5 text-[#6D5DFC]" />}
          label="Cours importés"
          value={isLoading ? "..." : String(stats?.documents_count ?? 0)}
        />
        <KpiCard
          icon={<FolderKanban className="h-5 w-5 text-[#2563EB]" />}
          label="Matières"
          value={isLoading ? "..." : String(stats?.subjects_count ?? 0)}
        />
        <KpiCard
          icon={<Layers className="h-5 w-5 text-[#14B8A6]" />}
          label="Flashcards"
          value={isLoading ? "..." : String(stats?.flashcards_count ?? 0)}
          sub={`${stats?.due_flashcards_count ?? 0} à revoir`}
        />
        <KpiCard
          icon={<CheckCircle2 className="h-5 w-5 text-[#22C55E]" />}
          label="QCM effectués"
          value={isLoading ? "..." : String(stats?.quizzes_completed_count ?? 0)}
        />
        <KpiCard
          icon={<Clock className="h-5 w-5 text-[#F59E0B]" />}
          label="Temps de révision"
          value={isLoading ? "..." : formatDuration(stats?.total_study_seconds ?? 0)}
        />
        <KpiCard
          icon={<Target className="h-5 w-5 text-[#6D5DFC]" />}
          label="Taux de réussite"
          value={isLoading ? "..." : `${stats?.average_success_rate ?? 0}%`}
        />
      </div>

      {/* Charts + Quick Actions / Weak Topics */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h2 className="text-base font-semibold">Progression des 7 derniers jours</h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Temps de révision réel (minutes) et score moyen
              </p>
            </div>
            <Badge variant="accent">
              <TrendingUp className="h-3.5 w-3.5" /> Données réelles
            </Badge>
          </div>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={stats?.daily_progression ?? []}>
                <defs>
                  <linearGradient id="colorMin" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#6D5DFC" stopOpacity={0.35} />
                    <stop offset="95%" stopColor="#6D5DFC" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" opacity={0.4} />
                <XAxis dataKey="label" fontSize={12} />
                <YAxis fontSize={12} />
                <Tooltip />
                <Area
                  type="monotone"
                  dataKey="minutes"
                  name="Minutes"
                  stroke="#6D5DFC"
                  strokeWidth={2.5}
                  fillOpacity={1}
                  fill="url(#colorMin)"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <div className="space-y-6">
          <Card>
            <h2 className="mb-3 text-base font-semibold">Notions à retravailler</h2>
            {stats?.weak_topics && stats.weak_topics.length > 0 ? (
              <div className="flex flex-wrap gap-2">
                {stats.weak_topics.map((wt) => (
                  <Badge key={wt.topic} variant="warning">
                    {wt.topic} ({wt.count})
                  </Badge>
                ))}
              </div>
            ) : (
              <p className="text-sm text-slate-500 dark:text-slate-400">
                Aucune lacune détectée pour le moment. Effectuez un QCM pour identifier vos axes d'amélioration.
              </p>
            )}
          </Card>

          <Card>
            <h2 className="mb-3 text-base font-semibold">Activités récentes</h2>
            {stats?.recent_activities && stats.recent_activities.length > 0 ? (
              <ul className="space-y-2.5">
                {stats.recent_activities.slice(0, 5).map((act, i) => (
                  <li
                    key={i}
                    className="flex items-center justify-between gap-2 rounded-xl bg-slate-50 px-3 py-2 text-xs dark:bg-slate-800/60"
                  >
                    <span className="truncate font-medium">{act.title}</span>
                    <Badge variant={act.type === "quiz" ? "primary" : "default"}>
                      {act.status}
                    </Badge>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-sm text-slate-500 dark:text-slate-400">
                Aucune activité enregistrée. Importez votre premier cours pour commencer !
              </p>
            )}
          </Card>
        </div>
      </div>
    </div>
  );
}

function KpiCard({
  icon,
  label,
  value,
  sub,
}: {
  icon: React.ReactNode;
  label: string;
  value: string;
  sub?: string;
}) {
  return (
    <Card className="flex flex-col justify-between gap-2 p-4">
      <div className="flex items-center justify-between">
        <span className="text-xs font-medium text-slate-500 dark:text-slate-400">{label}</span>
        <div className="rounded-xl bg-slate-100 p-2 dark:bg-slate-800">{icon}</div>
      </div>
      <div>
        <div className="text-2xl font-bold tracking-tight">{value}</div>
        {sub && <div className="text-xs text-[#14B8A6]">{sub}</div>}
      </div>
    </Card>
  );
}
