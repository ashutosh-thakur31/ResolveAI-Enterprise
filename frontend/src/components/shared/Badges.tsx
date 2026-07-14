import type { TicketPriority, TicketStatus, TicketCategory } from "@/types";
import { PRIORITY_COLOR, STATUS_LABEL } from "@/utils/sla";
import clsx from "clsx";

export function PriorityBadge({ priority }: { priority?: TicketPriority | null }) {
  if (!priority) return <span className="text-muted text-xs">—</span>;
  const color = PRIORITY_COLOR[priority];
  return (
    <span
      className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded-full text-xs font-medium border"
      style={{ color, borderColor: color + "55", backgroundColor: color + "14" }}
    >
      <span className="w-1.5 h-1.5 rounded-full" style={{ backgroundColor: color }} />
      {priority.toUpperCase()}
    </span>
  );
}

const STATUS_STYLES: Record<TicketStatus, string> = {
  open: "text-signal border-signal/40 bg-signal/10",
  queued: "text-amber border-amber/40 bg-amber/10",
  assigned: "text-signal border-signal/40 bg-signal/10",
  in_progress: "text-amber border-amber/40 bg-amber/10",
  resolved: "text-mint border-mint/40 bg-mint/10",
  closed: "text-muted border-line bg-surface-2",
  escalated: "text-ember border-ember/40 bg-ember/10",
  rejected: "text-ember border-ember/40 bg-ember/10",
};

export function StatusBadge({ status }: { status: TicketStatus }) {
  return (
    <span className={clsx("inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium border", STATUS_STYLES[status])}>
      {STATUS_LABEL[status] || status}
    </span>
  );
}

const CATEGORY_ICON: Record<TicketCategory, string> = {
  network: "📡",
  hardware: "🖥️",
  software: "🧩",
  printer: "🖨️",
  security: "🛡️",
  email: "✉️",
  cloud: "☁️",
  database: "🗄️",
  server: "🖧",
};

export function CategoryTag({ category }: { category?: TicketCategory | null }) {
  if (!category) return <span className="text-muted text-xs">Unclassified</span>;
  return (
    <span className="inline-flex items-center gap-1.5 text-xs text-primary">
      <span>{CATEGORY_ICON[category]}</span>
      <span className="capitalize">{category}</span>
    </span>
  );
}
