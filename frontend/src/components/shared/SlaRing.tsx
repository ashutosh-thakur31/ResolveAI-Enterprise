import type { Ticket } from "@/types";
import { slaProgress, formatRemaining, PRIORITY_COLOR } from "@/utils/sla";
import { useNow } from "@/hooks/useNow";

interface SlaRingProps {
  ticket: Ticket;
  size?: number;
  tickMs?: number;
  showLabel?: boolean;
}

/**
 * The one signature visual element of ResolveAI: a live, color-coded ring
 * showing how much of a ticket's SLA window has elapsed. Green/cyan when
 * healthy, amber as it tightens, red and pulsing once breached — the same
 * shape appears on ticket cards, tables, and the ticket detail page so it
 * reads as the product's "heartbeat".
 */
export function SlaRing({ ticket, size = 56, tickMs = 30000, showLabel = true }: SlaRingProps) {
  const now = useNow(tickMs);

  if (!ticket.sla_deadline || !ticket.priority) {
    return (
      <div className="flex flex-col items-center gap-1 text-muted" style={{ width: size }}>
        <div
          className="rounded-full border-2 border-line flex items-center justify-center text-[10px]"
          style={{ width: size, height: size }}
        >
          N/A
        </div>
      </div>
    );
  }

  const { pct, remainingMs, breached } = slaProgress(ticket, now);
  const color = breached ? "#F0483E" : PRIORITY_COLOR[ticket.priority] || "#22D3C7";

  const radius = (size - 8) / 2;
  const circumference = 2 * Math.PI * radius;
  const dashOffset = circumference * (1 - pct);

  return (
    <div className="flex flex-col items-center gap-1">
      <div className={breached ? "animate-pulseRing" : ""} style={{ width: size, height: size }}>
        <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`}>
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="none"
            stroke="var(--border-line)"
            strokeWidth={4}
          />
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="none"
            stroke={color}
            strokeWidth={4}
            strokeLinecap="round"
            strokeDasharray={circumference}
            strokeDashoffset={dashOffset}
            transform={`rotate(-90 ${size / 2} ${size / 2})`}
            style={{ transition: "stroke-dashoffset 0.6s ease" }}
          />
          <text
            x="50%"
            y="50%"
            dominantBaseline="middle"
            textAnchor="middle"
            className="font-mono"
            fontSize={size * 0.22}
            fill={color}
          >
            {Math.round(pct * 100)}%
          </text>
        </svg>
      </div>
      {showLabel && (
        <span className="font-mono text-[11px]" style={{ color }}>
          {formatRemaining(remainingMs)}
        </span>
      )}
    </div>
  );
}
