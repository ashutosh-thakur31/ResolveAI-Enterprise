import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { useAuth } from "@/context/AuthContext";
import { ticketsApi, dashboardApi } from "@/api/endpoints";
import { StatCard, Card, LoadingState } from "@/components/shared/Card";
import { TicketTable } from "@/components/shared/TicketTable";
import { PlusIcon } from "@heroicons/react/24/outline";

function EmployeeHome() {
  const { data: tickets, isLoading } = useQuery({
    queryKey: ["tickets", "mine"],
    queryFn: () => ticketsApi.list().then((r) => r.data),
  });

  if (isLoading) return <LoadingState />;

  const open = (tickets || []).filter((t) => !["closed", "resolved"].includes(t.status));
  const closed = (tickets || []).filter((t) => t.status === "closed");

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="font-display font-semibold text-xl">Welcome back</h2>
          <p className="text-sm text-muted">Here's what's happening with your tickets.</p>
        </div>
        <Link
          to="/tickets/new"
          className="flex items-center gap-1.5 bg-signal text-void font-medium rounded-lg px-4 py-2 text-sm hover:opacity-90"
        >
          <PlusIcon className="w-4 h-4" /> Raise Ticket
        </Link>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <StatCard label="Total Tickets" value={tickets?.length ?? 0} />
        <StatCard label="Open / In Progress" value={open.length} accent="#F5A524" />
        <StatCard label="Closed" value={closed.length} accent="#34D399" />
      </div>

      <div>
        <h3 className="font-medium mb-3">Recent tickets</h3>
        <TicketTable tickets={(tickets || []).slice(0, 8)} />
      </div>
    </div>
  );
}

function EngineerHome() {
  const { data: tickets, isLoading } = useQuery({
    queryKey: ["tickets", "mine"],
    queryFn: () => ticketsApi.list().then((r) => r.data),
  });

  if (isLoading) return <LoadingState />;

  const active = (tickets || []).filter((t) => ["assigned", "in_progress"].includes(t.status));
  const critical = (tickets || []).filter((t) => t.priority === "critical");

  return (
    <div className="space-y-6">
      <div>
        <h2 className="font-display font-semibold text-xl">Your queue</h2>
        <p className="text-sm text-muted">Tickets assigned to you by the smart assignment engine.</p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <StatCard label="Active Tickets" value={active.length} />
        <StatCard label="Critical" value={critical.length} accent="#F0483E" />
        <StatCard label="Total Assigned" value={tickets?.length ?? 0} accent="#34D399" />
      </div>

      <TicketTable tickets={tickets || []} />
    </div>
  );
}

function ManagementHome() {
  const { data: summary, isLoading } = useQuery({
    queryKey: ["dashboard", "summary"],
    queryFn: () => dashboardApi.summary().then((r) => r.data),
  });
  const { data: tickets } = useQuery({
    queryKey: ["tickets", "recent"],
    queryFn: () => ticketsApi.list().then((r) => r.data),
  });

  if (isLoading) return <LoadingState />;
  if (!summary) return null;

  return (
    <div className="space-y-6">
      <div>
        <h2 className="font-display font-semibold text-xl">Operations overview</h2>
        <p className="text-sm text-muted">Live snapshot across all departments and branches.</p>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <StatCard label="Total Tickets" value={summary.total_tickets} />
        <StatCard label="Open" value={summary.open_tickets} accent="#F5A524" />
        <StatCard label="Critical" value={summary.critical_tickets} accent="#F0483E" />
        <StatCard label="SLA Breached" value={summary.sla_breached} accent="#F0483E" />
        <StatCard label="In Progress" value={summary.in_progress_tickets} accent="#22D3C7" />
        <StatCard label="Closed" value={summary.closed_tickets} accent="#34D399" />
        <StatCard label="Avg Resolution" value={summary.avg_resolution_hours} suffix="hrs" />
      </div>

      <Card>
        <Link to="/analytics" className="text-sm text-signal hover:underline">
          View full analytics & reports →
        </Link>
      </Card>

      <div>
        <h3 className="font-medium mb-3">Recent tickets</h3>
        <TicketTable tickets={(tickets || []).slice(0, 10)} />
      </div>
    </div>
  );
}

export function DashboardHome() {
  const { user } = useAuth();
  if (!user) return null;

  if (user.role === "employee") return <EmployeeHome />;
  if (user.role === "engineer") return <EngineerHome />;
  return <ManagementHome />; // team_lead, manager, super_admin
}
