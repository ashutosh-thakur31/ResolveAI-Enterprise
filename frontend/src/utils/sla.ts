import type { Ticket } from "@/types";

export function slaProgress(ticket: Ticket, now: Date = new Date()) {
  if (!ticket.sla_deadline) return { pct: 0, remainingMs: 0, breached: false };

  const created = new Date(ticket.created_at).getTime();
  const deadline = new Date(ticket.sla_deadline).getTime();
  const total = deadline - created;
  const elapsed = now.getTime() - created;
  const pct = total > 0 ? Math.min(Math.max(elapsed / total, 0), 1) : 1;
  const remainingMs = deadline - now.getTime();

  return { pct, remainingMs, breached: remainingMs <= 0 };
}

export function formatRemaining(ms: number): string {
  const abs = Math.abs(ms);
  const totalMinutes = Math.floor(abs / 60000);
  const hours = Math.floor(totalMinutes / 60);
  const minutes = totalMinutes % 60;
  const label = hours > 0 ? `${hours}h ${minutes}m` : `${minutes}m`;
  return ms < 0 ? `${label} overdue` : `${label} left`;
}

export const PRIORITY_COLOR: Record<string, string> = {
  critical: "#F0483E",
  high: "#F5A524",
  medium: "#22D3C7",
  low: "#34D399",
};

export const STATUS_LABEL: Record<string, string> = {
  open: "Open",
  queued: "Queued",
  assigned: "Assigned",
  in_progress: "In Progress",
  resolved: "Resolved",
  closed: "Closed",
  escalated: "Escalated",
  rejected: "Rejected",
};
