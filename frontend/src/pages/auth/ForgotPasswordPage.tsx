import { useState } from "react";
import { Link } from "react-router-dom";
import { authApi } from "@/api/endpoints";

export function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [sent, setSent] = useState(false);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      await authApi.forgotPassword(email);
    } finally {
      setSent(true);
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-app flex items-center justify-center px-4">
      <div className="w-full max-w-sm bg-surface border border-line rounded-2xl p-6">
        <h1 className="font-display font-semibold text-lg mb-1">Reset your password</h1>
        <p className="text-sm text-muted mb-5">We'll email you a reset token (check the server console in this demo).</p>

        {sent ? (
          <p className="text-sm text-mint">
            If that email exists in our system, a reset token has been sent. Use it on the{" "}
            <Link to="/reset-password" className="text-signal hover:underline">reset page</Link>.
          </p>
        ) : (
          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="text-xs text-muted">Email</label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="mt-1 w-full bg-surface-2 border border-line rounded-lg px-3 py-2 text-sm focus:border-signal outline-none"
              />
            </div>
            <button
              type="submit"
              disabled={loading}
              className="w-full bg-signal text-void font-medium rounded-lg py-2 text-sm hover:opacity-90 transition-opacity disabled:opacity-50"
            >
              {loading ? "Sending…" : "Send reset token"}
            </button>
          </form>
        )}

        <p className="text-xs text-muted mt-4 text-center">
          <Link to="/login" className="text-signal hover:underline">Back to sign in</Link>
        </p>
      </div>
    </div>
  );
}
