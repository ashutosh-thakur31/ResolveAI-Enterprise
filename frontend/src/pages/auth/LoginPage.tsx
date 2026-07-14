import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "@/context/AuthContext";

export function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      await login(email, password);
      navigate("/");
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Invalid email or password.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-app flex items-center justify-center px-4">
      <div className="w-full max-w-sm">
        <div className="flex items-center gap-2 justify-center mb-8">
          <div className="w-10 h-10 rounded-xl bg-signal/15 border border-signal/40 flex items-center justify-center">
            <span className="text-signal font-mono font-bold">R</span>
          </div>
          <div>
            <p className="font-display font-semibold">ResolveAI</p>
            <p className="text-[11px] text-muted">Enterprise Service Desk</p>
          </div>
        </div>

        <div className="bg-surface border border-line rounded-2xl p-6">
          <h1 className="font-display font-semibold text-lg mb-1">Sign in</h1>
          <p className="text-sm text-muted mb-5">Use your work email to access the desk.</p>

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="text-xs text-muted">Email</label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="mt-1 w-full bg-surface-2 border border-line rounded-lg px-3 py-2 text-sm focus:border-signal outline-none"
                placeholder="you@company.com"
              />
            </div>
            <div>
              <label className="text-xs text-muted">Password</label>
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="mt-1 w-full bg-surface-2 border border-line rounded-lg px-3 py-2 text-sm focus:border-signal outline-none"
                placeholder="••••••••"
              />
            </div>

            {error && <p className="text-xs text-ember">{error}</p>}

            <button
              type="submit"
              disabled={loading}
              className="w-full bg-signal text-void font-medium rounded-lg py-2 text-sm hover:opacity-90 transition-opacity disabled:opacity-50"
            >
              {loading ? "Signing in…" : "Sign in"}
            </button>
          </form>

          <div className="flex items-center justify-between mt-4 text-xs">
            <Link to="/forgot-password" className="text-signal hover:underline">Forgot password?</Link>
            <Link to="/register" className="text-muted hover:text-primary">Create account</Link>
          </div>
        </div>

        <p className="text-center text-[11px] text-muted mt-6">
          Demo: admin@resolveai-corp.com / Password@123
        </p>
      </div>
    </div>
  );
}
