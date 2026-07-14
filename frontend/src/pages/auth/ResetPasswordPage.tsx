import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { authApi } from "@/api/endpoints";

export function ResetPasswordPage() {
  const navigate = useNavigate();
  const [token, setToken] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      await authApi.resetPassword(token, password);
      setSuccess(true);
      setTimeout(() => navigate("/login"), 1500);
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Could not reset password. Check the token.");
    }
  };

  return (
    <div className="min-h-screen bg-app flex items-center justify-center px-4">
      <div className="w-full max-w-sm bg-surface border border-line rounded-2xl p-6">
        <h1 className="font-display font-semibold text-lg mb-1">Set a new password</h1>
        <p className="text-sm text-muted mb-5">Paste the token you were emailed and choose a new password.</p>

        {success ? (
          <p className="text-sm text-mint">Password reset! Redirecting to sign in…</p>
        ) : (
          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="text-xs text-muted">Reset token</label>
              <textarea
                required
                value={token}
                onChange={(e) => setToken(e.target.value)}
                rows={3}
                className="mt-1 w-full bg-surface-2 border border-line rounded-lg px-3 py-2 text-xs font-mono focus:border-signal outline-none"
              />
            </div>
            <div>
              <label className="text-xs text-muted">New password</label>
              <input
                type="password"
                required
                minLength={8}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="mt-1 w-full bg-surface-2 border border-line rounded-lg px-3 py-2 text-sm focus:border-signal outline-none"
              />
            </div>
            {error && <p className="text-xs text-ember">{error}</p>}
            <button
              type="submit"
              className="w-full bg-signal text-void font-medium rounded-lg py-2 text-sm hover:opacity-90 transition-opacity"
            >
              Reset password
            </button>
          </form>
        )}
      </div>
    </div>
  );
}
