import { useQuery } from "@tanstack/react-query";
import type { ReactNode } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
  Cell,
} from "recharts";
import { fetchDashboard } from "../api";

const COLORS = ["#22c55e", "#f59e0b", "#ef4444"];

export function DashboardPage() {
  const q = useQuery({ queryKey: ["dashboard"], queryFn: fetchDashboard, refetchInterval: 15_000 });

  if (q.isLoading) return <p className="text-slate-400">불러오는 중…</p>;
  if (q.isError) return <p className="text-sentinel-danger">오류: {(q.error as Error).message}</p>;

  const d = q.data!;
  const cls = d.prompt_classification_recent_100;
  const pieData = [
    { name: "safe", value: cls.safe ?? 0 },
    { name: "suspicious", value: cls.suspicious ?? 0 },
    { name: "malicious", value: cls.malicious ?? 0 },
  ];
  const typeData = Object.entries(d.events_by_type).map(([name, value]) => ({ name, value }));

  return (
    <div className="space-y-6">
      <h1 className="text-xl font-semibold text-white">보안 대시보드</h1>
      <div className="grid md:grid-cols-3 gap-4">
        <Stat label="총 이벤트" value={String(d.total_events)} />
        <Stat label="평균 위험 점수" value={d.avg_risk_score_recent.toFixed(1)} />
        <Stat label="상위 에이전트 수" value={String(d.top_agents.length)} />
      </div>
      <div className="grid lg:grid-cols-2 gap-6">
        <Card title="최근 Prompt 분류 (최대 100건)">
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={pieData} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={90} label>
                  {pieData.map((_, i) => (
                    <Cell key={i} fill={COLORS[i % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </Card>
        <Card title="이벤트 유형">
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={typeData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e2a45" />
                <XAxis dataKey="name" stroke="#94a3b8" tick={{ fontSize: 11 }} />
                <YAxis stroke="#94a3b8" />
                <Tooltip contentStyle={{ background: "#111a2e", border: "1px solid #1e2a45" }} />
                <Bar dataKey="value" fill="#3b82f6" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>
      <Card title="시간대별 이벤트 (최근 버킷)">
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={d.timeline_hourly}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e2a45" />
              <XAxis dataKey="hour" stroke="#94a3b8" tick={{ fontSize: 10 }} />
              <YAxis stroke="#94a3b8" />
              <Tooltip contentStyle={{ background: "#111a2e", border: "1px solid #1e2a45" }} />
              <Line type="monotone" dataKey="count" stroke="#6366f1" strokeWidth={2} dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </Card>
      <Card title="에이전트별 활동 (상위 10)">
        <ul className="text-sm divide-y divide-sentinel-border">
          {d.top_agents.map((a) => (
            <li key={a.agent_id} className="py-2 flex justify-between">
              <span className="text-slate-300">{a.agent_id}</span>
              <span className="text-slate-500">{a.count}</span>
            </li>
          ))}
          {d.top_agents.length === 0 && <li className="text-slate-500 py-4">데이터 없음</li>}
        </ul>
      </Card>
    </div>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-xl border border-sentinel-border bg-sentinel-card p-4">
      <div className="text-xs text-slate-500 uppercase tracking-wide">{label}</div>
      <div className="text-2xl font-semibold text-white mt-1">{value}</div>
    </div>
  );
}

function Card({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="rounded-xl border border-sentinel-border bg-sentinel-card p-4">
      <h2 className="text-sm font-medium text-slate-300 mb-3">{title}</h2>
      {children}
    </div>
  );
}
