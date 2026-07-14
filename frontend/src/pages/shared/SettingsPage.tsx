import { useState } from "react";
import { useAuth } from "@/context/AuthContext";
import { authApi } from "@/api/endpoints";
import { Card } from "@/components/shared/Card";

export function SettingsPage() {
  const { user } = useAuth();
  const [oldPassword, setOldPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  if (!user) return null;

  const handleChangePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setMessage(null);
    setError(null);
    try {
      await authApi.changePassword(oldPassword, newPassword);
      setMessage("Password changed successfully.");
      setOldPassword("");
      setNewPassword("");
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Could not change password.");
    }
  };

  return (
    <div className="max-w-xl space-y-6">
      <div>
        <h2 className="font-display font-semibold text-xl">Settings</h2>
        <p className="text-sm text-muted">Your profile and account security.</p>
      </div>

      <Card>
        <h3 className="font-medium mb-3">Profile</h3>
        <dl className="text-sm space-y-2">
          <div className="flex justify-between"><dt className="text-muted">Name</dt><dd>{user.full_name}</dd></div>
          <div className="flex justify-between"><dt className="text-muted">Email</dt><dd>{user.email}</dd></div>
          <div className="flex justify-between"><dt className="text-muted">Employee code</dt><dd className="font-mono">{user.employee_code}</dd></div>
          <div className="flex justify-between"><dt className="text-muted">Role</dt><dd className="capitalize">{user.role.replace("_", " ")}</dd></div>
          {user.designation && <div className="flex justify-between"><dt className="text-muted">Designation</dt><dd>{user.designation}</dd></div>}
        </dl>
      </Card>

      <Card>
        <h3 className="font-medium mb-3">Change password</h3>
        <form onSubmit={handleChangePassword} className="space-y-3">
          <input
            type="password"
            required
            placeholder="Current password"
            value={oldPassword}
            onChange={(e) => setOldPassword(e.target.value)}
            className="w-full bg-surface-2 border border-line rounded-lg px-3 py-2 text-sm"
          />
          <input
            type="password"
            required
            minLength={8}
            placeholder="New password"
            value={newPassword}
            onChange={(e) => setNewPassword(e.target.value)}
            className="w-full bg-surface-2 border border-line rounded-lg px-3 py-2 text-sm"
          />
          {message && <p className="text-xs text-mint">{message}</p>}
          {error && <p className="text-xs text-ember">{error}</p>}
          <button className="bg-signal text-void px-4 py-2 rounded-lg text-sm font-medium">Update password</button>
        </form>
      </Card>
    </div>
  );
}
