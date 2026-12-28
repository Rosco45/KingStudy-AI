import { useQuery } from "@tanstack/react-query";
import { Download } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api, apiUrl, type DashboardStats } from "@/lib/api";
import { formatDuration } from "@/lib/utils";
import { Badge, Button, Card } from "@/components/ui/primitives";

export function StatisticsPage() {
  const { data: stats } = useQuery<DashboardStats>({
    queryKey: ["statistics"],
    queryFn: async () => (await api.get("/statistics")).data,
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Statistiques de progression</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Indicateurs réels basés uniquement sur vos sessions, flashcards et QCM complétés.
          </p>
        </div>
        <a href={apiUrl("/statistics/export")}>
          <Button variant="outline">
            <Download className="h-4 w-4" /> Exporter CSV
          </Button>
        </a>
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-4">
        <Card>
          <div className="text-xs text-slate-500">Temps total d'étude</div>
          <div className="mt-1 text-2xl font-bold">
            {formatDuration(stats?.total_study_seconds ?? 0)}
          </div>
        </Card>
        <Card>
          <div className="text-xs text-slate-500">Taux moyen de réussite</div>
          <div className="mt-1 text-2xl font-bold text-[#6D5DFC]">
            {stats?.average_success_rate ?? 0}%
          </div>
        </Card>
        <Card>
          <div className="text-xs text-slate-500">Flashcards maîtrisées</div>
          <div className="mt-1 text-2xl font-bold text-[#22C55E]">
            {stats?.mastered_flashcards_count ?? 0} / {stats?.flashcards_count ?? 0}
          </div>
        </Card>
        <Card>
          <div className="text-xs text-slate-500">QCM terminés</div>
          <div className="mt-1 text-2xl font-bold text-[#2563EB]">
            {stats?.quizzes_completed_count ?? 0}
          </div>
        </Card>
      </div>

      <Card>
        <h2 className="mb-4 text-base font-semibold">Activité et scores quotidiens</h2>
        <div className="h-72 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={stats?.daily_progression ?? []}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" opacity={0.4} />
              <XAxis dataKey="label" fontSize={12} />
              <YAxis fontSize={12} />
              <Tooltip />
              <Bar dataKey="minutes" name="Minutes" fill="#6D5DFC" radius={[6, 6, 0, 0]} />
              <Bar dataKey="score" name="Score (%)" fill="#14B8A6" radius={[6, 6, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </Card>

      <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
        <Card>
          <h2 className="mb-3 text-base font-semibold">Matières les mieux maîtrisées</h2>
          {stats?.best_subjects && stats.best_subjects.length > 0 ? (
            <div className="space-y-2">
              {stats.best_subjects.map((s) => (
                <div key={s.subject_id} className="flex items-center justify-between text-sm">
                  <span>{s.name}</span>
                  <Badge variant="success">{s.average_percentage}%</Badge>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-sm text-slate-500">Aucune donnée par matière pour l'instant.</p>
          )}
        </Card>

        <Card>
          <h2 className="mb-3 text-base font-semibold">Matières à renforcer</h2>
          {stats?.weakest_subjects && stats.weakest_subjects.length > 0 ? (
            <div className="space-y-2">
              {stats.weakest_subjects.map((s) => (
                <div key={s.subject_id} className="flex items-center justify-between text-sm">
                  <span>{s.name}</span>
                  <Badge variant="warning">{s.average_percentage}%</Badge>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-sm text-slate-500">Aucune donnée par matière pour l'instant.</p>
          )}
        </Card>
      </div>
    </div>
  );
}
