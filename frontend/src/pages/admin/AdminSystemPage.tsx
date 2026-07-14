import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { adminApi } from "@/api/endpoints";
import { Card, LoadingState } from "@/components/shared/Card";
import { format } from "date-fns";
import { useState } from "react";

export function AdminSystemPage() {
  const queryClient = useQueryClient();
  const [backupMessage, setBackupMessage] = useState<string | null>(null);

  const { data: logs, isLoading } = useQuery({
    queryKey: ["audit-logs"],
    queryFn: () => adminApi.auditLogs().then((r) => r.data as any[]),
  });

  const { data: backups } = useQuery({
    queryKey: ["backups"],
    queryFn: () => adminApi.listBackups().then((r) => r.data),
  });

  const backupMutation = useMutation({
    mutationFn: () => adminApi.backup(),
    onSuccess: (res) => {
      setBackupMessage(`Backup created: ${res.data.filename}`);
      queryClient.invalidateQueries({ queryKey: ["backups"] });
    },
    onError: () => setBackupMessage("Backup failed — check that pg_dump is available in the container."),
  });

  return (
    <div className="space-y-6">
      <div>
        <h2 className="font-display font-semibold text-xl">System controls</h2>
        <p className="text-sm text-muted">Audit trail and database backups.</p>
      </div>

      <Card>
        <div className="flex items-center justify-between mb-3">
          <h3 className="font-medium">Database backup</h3>
          <button
            onClick={() => backupMutation.mutate()}
            disabled={backupMutation.isPending}
            className="bg-signal text-void px-4 py-2 rounded-lg text-sm font-medium disabled:opacity-50"
          >
            {backupMutation.isPending ? "Backing up…" : "Create backup now"}
          </button>
        </div>
        {backupMessage && <p className="text-xs text-mint mb-3">{backupMessage}</p>}
        <ul className="text-sm space-y-1">
          {(backups || []).map((b) => <li key={b} className="font-mono text-xs text-muted">{b}</li>)}
          {(backups || []).length === 0 && <p className="text-xs text-muted">No backups yet.</p>}
        </ul>
      </Card>

      <Card>
        <h3 className="font-medium mb-3">Audit logs</h3>
        {isLoading ? <LoadingState /> : (
          <div className="max-h-96 overflow-y-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-muted text-xs uppercase border-b border-line">
                  <th className="py-2">Action</th>
                  <th className="py-2">Entity</th>
                  <th className="py-2">User</th>
                  <th className="py-2">When</th>
                </tr>
              </thead>
              <tbody>
                {(logs || []).map((log) => (
                  <tr key={log.id} className="border-b border-line last:border-0">
                    <td className="py-2 font-mono text-xs">{log.action}</td>
                    <td className="py-2 text-muted text-xs">{log.entity} #{log.entity_id}</td>
                    <td className="py-2 text-xs">{log.user_id}</td>
                    <td className="py-2 text-muted text-xs">{format(new Date(log.created_at), "dd MMM, HH:mm")}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
}
