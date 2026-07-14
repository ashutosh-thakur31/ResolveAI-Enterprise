import { useNavigate } from "react-router-dom";
import type { Ticket } from "@/types";
import { PriorityBadge, StatusBadge, CategoryTag } from "./Badges";
import { SlaRing } from "./SlaRing";
import { EmptyState } from "./Card";
import { format } from "date-fns";

export function TicketTable({ tickets }: { tickets: Ticket[] }) {
  const navigate = useNavigate();

  if (tickets.length === 0) {
    return <EmptyState title="No tickets here" description="Nothing matches this view right now." />;
  }

  return (
    <div className="bg-surface border border-line rounded-2xl overflow-hidden">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-line text-left text-muted text-xs uppercase tracking-wide">
            <th className="px-4 py-3 font-medium">Ticket</th>
            <th className="px-4 py-3 font-medium">Category</th>
            <th className="px-4 py-3 font-medium">Priority</th>
            <th className="px-4 py-3 font-medium">Status</th>
            <th className="px-4 py-3 font-medium">Created</th>
            <th className="px-4 py-3 font-medium text-center">SLA</th>
          </tr>
        </thead>
        <tbody>
          {tickets.map((t) => (
            <tr
              key={t.id}
              onClick={() => navigate(`/tickets/${t.id}`)}
              className="border-b border-line last:border-0 hover:bg-surface-2 cursor-pointer transition-colors"
            >
              <td className="px-4 py-3">
                <p className="font-mono text-xs text-signal">{t.ticket_number}</p>
                <p className="font-medium truncate max-w-[240px]">{t.issue_title}</p>
              </td>
              <td className="px-4 py-3"><CategoryTag category={t.category} /></td>
              <td className="px-4 py-3"><PriorityBadge priority={t.priority} /></td>
              <td className="px-4 py-3"><StatusBadge status={t.status} /></td>
              <td className="px-4 py-3 text-muted text-xs">{format(new Date(t.created_at), "dd MMM, HH:mm")}</td>
              <td className="px-4 py-3">
                <div className="flex justify-center">
                  <SlaRing ticket={t} size={40} showLabel={false} tickMs={60000} />
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
