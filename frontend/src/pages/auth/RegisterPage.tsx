import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { authApi } from "@/api/endpoints";

export function RegisterPage() {
  const navigate = useNavigate();
  const [form, setForm] = useState({ full_name: "", email: "", password: "", phone: "" });
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      await authApi.register({ ...form, role: "employee" });
      setSuccess(true);
      setTimeout(() => navigate("/login"), 2000);
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Could not create account.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-app flex items-center justify-center px-4">
      <div className="w-full max-w-sm">
        <div className="bg-surface border border-line rounded-2xl p-6">
          <h1 className="font-display font-semibold text-lg mb-1">Create your account</h1>
          <p className="text-sm text-muted mb-5">Registers as an Employee. An admin can change your role later.</p>

          {success ? (
            <p className="text-sm text-mint">Account created! Redirecting you to sign in…</p>
          ) : (
            <form onSubmit={handleSubmit} className="space-y-4">
              <div>
                <label className="text-xs text-muted">Full name</label>
                <input
                  required
                  value={form.full_name}
                  onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                  className="mt-1 w-full bg-surface-2 border border-line rounded-lg px-3 py-2 text-sm focus:border-signal outline-none"
                />
              </div>
              <div>
                <label className="text-xs text-muted">Email</label>
                <input
                  type="email"
                  required
                  value={form.email}
                  onChange={(e) => setForm({ ...form, email: e.target.value })}
                  className="mt-1 w-full bg-surface-2 border border-line rounded-lg px-3 py-2 text-sm focus:border-signal outline-none"
                />
              </div>
              <div>
                <label className="text-xs text-muted">Phone (optional)</label>
                <input
                  value={form.phone}
                  onChange={(e) => setForm({ ...form, phone: e.target.value })}
                  className="mt-1 w-full bg-surface-2 border border-line rounded-lg px-3 py-2 text-sm focus:border-signal outline-none"
                />
              </div>
              <div>
                <label className="text-xs text-muted">Password (min 8 characters)</label>
                <input
                  type="password"
                  required
                  minLength={8}
                  value={form.password}
                  onChange={(e) => setForm({ ...form, password: e.target.value })}
                  className="mt-1 w-full bg-surface-2 border border-line rounded-lg px-3 py-2 text-sm focus:border-signal outline-none"
                />
              </div>

              {error && <p className="text-xs text-ember">{error}</p>}

              <button
                type="submit"
                disabled={loading}
                className="w-full bg-signal text-void font-medium rounded-lg py-2 text-sm hover:opacity-90 transition-opacity disabled:opacity-50"
              >
                {loading ? "Creating…" : "Create account"}
              </button>
            </form>
          )}

          <p className="text-xs text-muted mt-4 text-center">
            Already have an account? <Link to="/login" className="text-signal hover:underline">Sign in</Link>
          </p>
        </div>
      </div>
    </div>
  );
}
