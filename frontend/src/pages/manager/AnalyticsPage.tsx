import { useQuery } from "@tanstack/react-query";
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer,
  PieChart, Pie, Cell, CartesianGrid,
} from "recharts";
import { dashboardApi } from "@/api/endpoints";
import { Card, StatCard, LoadingState } from "@/components/shared/Card";
import { PRIORITY_COLOR } from "@/utils/sla";
import { tokenStore } from "@/api/client";

const CATEGORY_COLORS = ["#22D3C7", "#F5A524", "#F0483E", "#34D399", "#8B5CF6", "#EC4899", "#0EA5E9", "#F97316", "#84CC16"];

async function downloadFile(url: string, filename: string) {
  const res = await fetch(url, {
    headers: { Authorization: `Bearer ${tokenStore.getAccess()}` },
  });
  const blob = await res.blob();
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = filename;
  link.click();
}

export function AnalyticsPage() {
  const { data: summary, isLoading } = useQuery({ queryKey: ["dashboard", "summary"], queryFn: () => dashboardApi.summary().then((r) => r.data) });
  const { data: categoryData } = useQuery({ queryKey: ["dashboard", "category"], queryFn: () => dashboardApi.categoryBreakdown().then((r) => r.data) });
  const { data: priorityData } = useQuery({ queryKey: ["dashboard", "priority"], queryFn: () => dashboardApi.priorityBreakdown().then((r) => r.data) });
  const { data: engineers } = useQuery({ queryKey: ["dashboard", "engineers"], queryFn: () => dashboardApi.engineerPerformance().then((r) => r.data) });

  if (isLoading || !summary) return <LoadingState />;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h2 className="font-display font-semibold text-xl">Analytics & Reports</h2>
          <p className="text-sm text-muted">SLA compliance, ticket trends, and engineer performance.</p>
        </div>
        <div className="flex gap-2">
          <button
            onClick={() => downloadFile(dashboardApi.exportExcelUrl, "resolveai_report.xlsx")}
            className="bg-surface-2 border border-line rounded-lg px-4 py-2 text-sm hover:bg-steel"
          >
            Export Excel
          </button>
          <button
            onClick={() => downloadFile(dashboardApi.exportPdfUrl, "resolveai_report.pdf")}
            className="bg-surface-2 border border-line rounded-lg px-4 py-2 text-sm hover:bg-steel"
          >
            Export PDF
          </button>
        </div>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <StatCard label="Total Tickets" value={summary.total_tickets} />
        <StatCard label="SLA Breached" value={summary.sla_breached} accent="#F0483E" />
        <StatCard label="Avg Resolution" value={summary.avg_resolution_hours} suffix="hrs" />
        <StatCard label="Critical" value={summary.critical_tickets} accent="#F0483E" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card>
          <h3 className="font-medium mb-4">Tickets by category</h3>
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={categoryData || []}>
              <CartesianGrid strokeDasharray="3 3" stroke="var(--border-line)" />
              <XAxis dataKey="category" tick={{ fontSize: 11, fill: "var(--text-muted)" }} />
              <YAxis tick={{ fontSize: 11, fill: "var(--text-muted)" }} />
              <Tooltip contentStyle={{ background: "var(--bg-surface)", border: "1px solid var(--border-line)", fontSize: 12 }} />
              <Bar dataKey="count" radius={[6, 6, 0, 0]}>
                {(categoryData || []).map((_, i) => (
                  <Cell key={i} fill={CATEGORY_COLORS[i % CATEGORY_COLORS.length]} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </Card>

        <Card>
          <h3 className="font-medium mb-4">Tickets by priority</h3>
          <ResponsiveContainer width="100%" height={260}>
            <PieChart>
              <Pie
                data={priorityData || []}
                dataKey="count"
                nameKey="priority"
                innerRadius={60}
                outerRadius={95}
                paddingAngle={3}
              >
                {(priorityData || []).map((entry, i) => (
                  <Cell key={i} fill={PRIORITY_COLOR[entry.priority] || "#8B96AD"} />
                ))}
              </Pie>
              <Tooltip contentStyle={{ background: "var(--bg-surface)", border: "1px solid var(--border-line)", fontSize: 12 }} />
            </PieChart>
          </ResponsiveContainer>
          <div className="flex flex-wrap gap-3 justify-center mt-2">
            {(priorityData || []).map((p) => (
              <div key={p.priority} className="flex items-center gap-1.5 text-xs">
                <span className="w-2 h-2 rounded-full" style={{ backgroundColor: PRIORITY_COLOR[p.priority] }} />
                {p.priority} ({p.count})
              </div>
            ))}
          </div>
        </Card>
      </div>

      <Card>
        <h3 className="font-medium mb-4">Engineer performance</h3>
        <table className="w-full text-sm">
          <thead>
            <tr className="text-left text-muted text-xs uppercase border-b border-line">
              <th className="py-2">Engineer</th>
              <th className="py-2">Resolved</th>
              <th className="py-2">Avg Resolution</th>
              <th className="py-2">Rating</th>
              <th className="py-2">Current Load</th>
            </tr>
          </thead>
          <tbody>
            {(engineers || []).map((e) => (
              <tr key={e.engineer_id} className="border-b border-line last:border-0">
                <td className="py-2">{e.full_name}</td>
                <td className="py-2 font-mono">{e.tickets_resolved}</td>
                <td className="py-2 font-mono">{e.avg_resolution_time_hours.toFixed(1)}h</td>
                <td className="py-2 font-mono text-amber">{e.avg_rating.toFixed(1)} ★</td>
                <td className="py-2 font-mono">{e.current_workload}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>
    </div>
  );
}
