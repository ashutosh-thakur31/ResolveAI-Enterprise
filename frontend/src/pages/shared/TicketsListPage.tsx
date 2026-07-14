import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ticketsApi } from "@/api/endpoints";
import { TicketTable } from "@/components/shared/TicketTable";
import { LoadingState } from "@/components/shared/Card";
import type { TicketStatus, TicketPriority } from "@/types";

const STATUS_OPTIONS: (TicketStatus | "")[] = ["", "open", "queued", "assigned", "in_progress", "resolved", "closed", "escalated"];
const PRIORITY_OPTIONS: (TicketPriority | "")[] = ["", "critical", "high", "medium", "low"];

export function TicketsListPage() {
  const [status, setStatus] = useState<TicketStatus | "">("");
  const [priority, setPriority] = useState<TicketPriority | "">("");

  const { data: tickets, isLoading } = useQuery({
    queryKey: ["tickets", "list", status, priority],
    queryFn: () =>
      ticketsApi
        .list({ status: status || undefined, priority: priority || undefined })
        .then((r) => r.data),
  });

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h2 className="font-display font-semibold text-xl">Tickets</h2>
          <p className="text-sm text-muted">Filtered to what your role can see.</p>
        </div>
        <div className="flex gap-2">
          <select
            value={status}
            onChange={(e) => setStatus(e.target.value as TicketStatus | "")}
            className="bg-surface-2 border border-line rounded-lg px-3 py-2 text-sm"
          >
            {STATUS_OPTIONS.map((s) => (
              <option key={s} value={s}>{s ? s.replace("_", " ") : "All statuses"}</option>
            ))}
          </select>
          <select
            value={priority}
            onChange={(e) => setPriority(e.target.value as TicketPriority | "")}
            className="bg-surface-2 border border-line rounded-lg px-3 py-2 text-sm"
          >
            {PRIORITY_OPTIONS.map((p) => (
              <option key={p} value={p}>{p ? p : "All priorities"}</option>
            ))}
          </select>
        </div>
      </div>

      {isLoading ? <LoadingState /> : <TicketTable tickets={tickets || []} />}
    </div>
  );
}
