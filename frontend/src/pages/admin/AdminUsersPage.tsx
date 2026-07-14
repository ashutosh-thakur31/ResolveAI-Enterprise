import { useState } from "react";
import { useQuery, useQueryClient, useMutation } from "@tanstack/react-query";
import { usersApi } from "@/api/endpoints";
import { Card, LoadingState } from "@/components/shared/Card";
import type { UserRole } from "@/types";

const ROLES: UserRole[] = ["employee", "engineer", "team_lead", "manager", "super_admin"];

export function AdminUsersPage() {
  const [roleFilter, setRoleFilter] = useState<UserRole | "">("");
  const queryClient = useQueryClient();

  const { data: users, isLoading } = useQuery({
    queryKey: ["users", roleFilter],
    queryFn: () => usersApi.list(roleFilter ? { role: roleFilter } : undefined).then((r) => r.data),
  });

  const invalidate = () => queryClient.invalidateQueries({ queryKey: ["users"] });
  const blockMutation = useMutation({ mutationFn: (id: number) => usersApi.block(id), onSuccess: invalidate });
  const unblockMutation = useMutation({ mutationFn: (id: number) => usersApi.unblock(id), onSuccess: invalidate });
  const roleMutation = useMutation({
    mutationFn: ({ id, role }: { id: number; role: UserRole }) => usersApi.update(id, { role }),
    onSuccess: invalidate,
  });

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h2 className="font-display font-semibold text-xl">User management</h2>
          <p className="text-sm text-muted">Block, unblock, or change roles for any account.</p>
        </div>
        <select
          value={roleFilter}
          onChange={(e) => setRoleFilter(e.target.value as UserRole | "")}
          className="bg-surface-2 border border-line rounded-lg px-3 py-2 text-sm"
        >
          <option value="">All roles</option>
          {ROLES.map((r) => <option key={r} value={r}>{r.replace("_", " ")}</option>)}
        </select>
      </div>

      {isLoading ? (
        <LoadingState />
      ) : (
        <Card className="p-0 overflow-hidden">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-muted text-xs uppercase border-b border-line">
                <th className="px-4 py-3">Name</th>
                <th className="px-4 py-3">Email</th>
                <th className="px-4 py-3">Role</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Actions</th>
              </tr>
            </thead>
            <tbody>
              {(users || []).map((u) => (
                <tr key={u.id} className="border-b border-line last:border-0">
                  <td className="px-4 py-3">
                    <p className="font-medium">{u.full_name}</p>
                    <p className="text-xs text-muted font-mono">{u.employee_code}</p>
                  </td>
                  <td className="px-4 py-3 text-muted">{u.email}</td>
                  <td className="px-4 py-3">
                    <select
                      value={u.role}
                      onChange={(e) => roleMutation.mutate({ id: u.id, role: e.target.value as UserRole })}
                      className="bg-surface-2 border border-line rounded px-2 py-1 text-xs"
                    >
                      {ROLES.map((r) => <option key={r} value={r}>{r.replace("_", " ")}</option>)}
                    </select>
                  </td>
                  <td className="px-4 py-3">
                    {u.is_blocked ? (
                      <span className="text-ember text-xs">Blocked</span>
                    ) : (
                      <span className="text-mint text-xs">Active</span>
                    )}
                  </td>
                  <td className="px-4 py-3">
                    {u.is_blocked ? (
                      <button onClick={() => unblockMutation.mutate(u.id)} className="text-xs text-signal hover:underline">
                        Unblock
                      </button>
                    ) : (
                      <button onClick={() => blockMutation.mutate(u.id)} className="text-xs text-ember hover:underline">
                        Block
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
    </div>
  );
}
