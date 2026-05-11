import { useQuery } from "@tanstack/react-query";
import { useMemo, useState } from "react";
import { fetchAudit } from "../api";
import { useUiStore } from "../store/ui";

export function AuditPage() {
  const { auditAgentFilter, auditTypeFilter, setAuditAgentFilter, setAuditTypeFilter } = useUiStore();
  const [selectedId, setSelectedId] = useState<number | null>(null);

  const params = useMemo(() => {
    const p = new URLSearchParams();
    p.set("limit", "80");
    if (auditAgentFilter.trim()) p.set("agent_id", auditAgentFilter.trim());
    if (auditTypeFilter.trim()) p.set("event_type", auditTypeFilter.trim());
    return p;
  }, [auditAgentFilter, auditTypeFilter]);

  const q = useQuery({
    queryKey: ["audit", params.toString()],
    queryFn: () => fetchAudit(params),
  });

  const rows = q.data ?? [];
  const selected = rows.find((r) => r.id === selectedId);

  return (
    <div className="space-y-4">
      <h1 className="text-xl font-semibold text-white">감사 로그</h1>
      <div className="flex flex-wrap gap-3">
        <input
          className="bg-sentinel-card border border-sentinel-border rounded-lg px-3 py-2 text-sm w-48"
          placeholder="agent_id 필터"
          value={auditAgentFilter}
          onChange={(e) => setAuditAgentFilter(e.target.value)}
        />
        <select
          className="bg-sentinel-card border border-sentinel-border rounded-lg px-3 py-2 text-sm"
          value={auditTypeFilter}
          onChange={(e) => setAuditTypeFilter(e.target.value)}
        >
          <option value="">전체 유형</option>
          <option value="prompt_analyze">prompt_analyze</option>
          <option value="tool_execute">tool_execute</option>
        </select>
      </div>
      {q.isLoading && <p className="text-slate-400">불러오는 중…</p>}
      {q.isError && <p className="text-sentinel-danger">{(q.error as Error).message}</p>}
      <div className="grid lg:grid-cols-2 gap-4">
        <div className="rounded-xl border border-sentinel-border overflow-hidden">
          <table className="w-full text-sm">
            <thead className="bg-sentinel-bg text-slate-400 text-left">
              <tr>
                <th className="p-2">시간</th>
                <th className="p-2">에이전트</th>
                <th className="p-2">유형</th>
                <th className="p-2">점수</th>
                <th className="p-2">차단</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr
                  key={r.id}
                  onClick={() => setSelectedId(r.id)}
                  className={`border-t border-sentinel-border cursor-pointer hover:bg-sentinel-bg/80 ${
                    selectedId === r.id ? "bg-sentinel-bg/80" : ""
                  }`}
                >
                  <td className="p-2 text-slate-500 whitespace-nowrap">{r.created_at.slice(0, 19)}</td>
                  <td className="p-2 text-slate-300">{r.agent_id}</td>
                  <td className="p-2 text-slate-400">{r.event_type}</td>
                  <td className="p-2">{r.risk_score}</td>
                  <td className="p-2">{r.blocked ? "예" : ""}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="rounded-xl border border-sentinel-border bg-sentinel-card p-4 min-h-[320px]">
          <h2 className="text-sm font-medium text-slate-300 mb-2">상세</h2>
          {!selected && <p className="text-slate-500 text-sm">행을 선택하세요.</p>}
          {selected && (
            <pre className="text-xs text-slate-400 overflow-auto max-h-[480px] whitespace-pre-wrap break-all">
              {JSON.stringify({ payload: selected.payload, decision: selected.decision }, null, 2)}
            </pre>
          )}
        </div>
      </div>
    </div>
  );
}
