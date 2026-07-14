import { useState } from "react";
import { useQuery, useQueryClient, useMutation } from "@tanstack/react-query";
import { orgApi } from "@/api/endpoints";
import { Card, LoadingState } from "@/components/shared/Card";

export function AdminOrgPage() {
  const queryClient = useQueryClient();
  const [deptName, setDeptName] = useState("");
  const [branchName, setBranchName] = useState("");
  const [branchLocation, setBranchLocation] = useState("");

  const { data: departments, isLoading: loadingDepts } = useQuery({
    queryKey: ["departments"], queryFn: () => orgApi.departments().then((r) => r.data),
  });
  const { data: branches, isLoading: loadingBranches } = useQuery({
    queryKey: ["branches"], queryFn: () => orgApi.branches().then((r) => r.data),
  });

  const createDept = useMutation({
    mutationFn: () => orgApi.createDepartment(deptName),
    onSuccess: () => { setDeptName(""); queryClient.invalidateQueries({ queryKey: ["departments"] }); },
  });
  const createBranch = useMutation({
    mutationFn: () => orgApi.createBranch(branchName, branchLocation),
    onSuccess: () => { setBranchName(""); setBranchLocation(""); queryClient.invalidateQueries({ queryKey: ["branches"] }); },
  });
  const deleteDept = useMutation({
    mutationFn: (id: number) => orgApi.deleteDepartment(id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["departments"] }),
  });
  const deleteBranch = useMutation({
    mutationFn: (id: number) => orgApi.deleteBranch(id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["branches"] }),
  });

  return (
    <div className="space-y-6">
      <div>
        <h2 className="font-display font-semibold text-xl">Departments & Branches</h2>
        <p className="text-sm text-muted">Manage your org structure.</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card>
          <h3 className="font-medium mb-3">Departments</h3>
          <form
            onSubmit={(e) => { e.preventDefault(); if (deptName.trim()) createDept.mutate(); }}
            className="flex gap-2 mb-4"
          >
            <input
              value={deptName}
              onChange={(e) => setDeptName(e.target.value)}
              placeholder="New department name"
              className="flex-1 bg-surface-2 border border-line rounded-lg px-3 py-2 text-sm"
            />
            <button className="bg-signal text-void px-4 rounded-lg text-sm font-medium">Add</button>
          </form>
          {loadingDepts ? <LoadingState /> : (
            <ul className="space-y-1">
              {(departments || []).map((d) => (
                <li key={d.id} className="flex items-center justify-between px-3 py-2 rounded-lg hover:bg-surface-2 text-sm">
                  {d.name}
                  <button onClick={() => deleteDept.mutate(d.id)} className="text-xs text-ember hover:underline">Remove</button>
                </li>
              ))}
            </ul>
          )}
        </Card>

        <Card>
          <h3 className="font-medium mb-3">Branches</h3>
          <form
            onSubmit={(e) => { e.preventDefault(); if (branchName.trim()) createBranch.mutate(); }}
            className="flex gap-2 mb-4"
          >
            <input
              value={branchName}
              onChange={(e) => setBranchName(e.target.value)}
              placeholder="Branch name"
              className="flex-1 bg-surface-2 border border-line rounded-lg px-3 py-2 text-sm"
            />
            <input
              value={branchLocation}
              onChange={(e) => setBranchLocation(e.target.value)}
              placeholder="Location"
              className="flex-1 bg-surface-2 border border-line rounded-lg px-3 py-2 text-sm"
            />
            <button className="bg-signal text-void px-4 rounded-lg text-sm font-medium">Add</button>
          </form>
          {loadingBranches ? <LoadingState /> : (
            <ul className="space-y-1">
              {(branches || []).map((b) => (
                <li key={b.id} className="flex items-center justify-between px-3 py-2 rounded-lg hover:bg-surface-2 text-sm">
                  <span>{b.name} <span className="text-muted text-xs">— {b.location}</span></span>
                  <button onClick={() => deleteBranch.mutate(b.id)} className="text-xs text-ember hover:underline">Remove</button>
                </li>
              ))}
            </ul>
          )}
        </Card>
      </div>
    </div>
  );
}
