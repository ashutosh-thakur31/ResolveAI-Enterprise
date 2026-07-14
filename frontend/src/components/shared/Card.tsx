import { ReactNode } from "react";
import clsx from "clsx";

export function Card({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <div className={clsx("bg-surface border border-line rounded-2xl p-5", className)}>
      {children}
    </div>
  );
}

export function StatCard({
  label,
  value,
  accent = "#22D3C7",
  suffix,
}: {
  label: string;
  value: string | number;
  accent?: string;
  suffix?: string;
}) {
  return (
    <Card className="flex flex-col gap-1">
      <p className="text-xs text-muted uppercase tracking-wide">{label}</p>
      <p className="font-mono text-2xl font-semibold" style={{ color: accent }}>
        {value}
        {suffix && <span className="text-sm text-muted ml-1">{suffix}</span>}
      </p>
    </Card>
  );
}

export function LoadingState({ label = "Loading…" }: { label?: string }) {
  return (
    <div className="flex items-center justify-center py-16 text-muted text-sm gap-2">
      <span className="w-4 h-4 border-2 border-signal border-t-transparent rounded-full animate-spin" />
      {label}
    </div>
  );
}

export function EmptyState({ title, description }: { title: string; description?: string }) {
  return (
    <div className="text-center py-16 border border-dashed border-line rounded-2xl">
      <p className="font-medium text-primary">{title}</p>
      {description && <p className="text-sm text-muted mt-1">{description}</p>}
    </div>
  );
}
