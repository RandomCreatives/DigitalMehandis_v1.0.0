"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { Eye, EyeOff } from "lucide-react";
import { useAuthStore } from "@/store/authStore";
import { getApiErrorMessage } from "@/lib/api";
import { useTheme } from "@/components/ThemeProvider";

export default function LoginPage() {
  const router = useRouter();
  const login  = useAuthStore((s) => s.login);
  const { theme } = useTheme();
  const dark = theme === "dark";

  const [email, setEmail]       = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError]       = useState("");
  const [loading, setLoading]   = useState(false);

  const glassBg  = dark ? "rgba(255,255,255,0.05)" : "rgba(255,255,255,0.85)";
  const glassBdr = dark ? "rgba(255,255,255,0.10)" : "rgba(9,20,38,0.12)";
  const textPri  = dark ? "#ffffff"                : "#091426";
  const textMuted= dark ? "rgba(255,255,255,0.55)" : "rgba(9,20,38,0.60)";
  const textFaint= dark ? "rgba(255,255,255,0.35)" : "rgba(9,20,38,0.40)";
  const inputBg  = dark ? "rgba(255,255,255,0.06)" : "rgba(255,255,255,0.95)";
  const inputBdr = dark ? "rgba(255,255,255,0.12)" : "rgba(9,20,38,0.15)";
  const inputTxt = dark ? "rgba(255,255,255,0.85)" : "#091426";

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(""); setLoading(true);
    try {
      await login(email, password);
      router.push("/dashboard");
      router.refresh();
    } catch (err) {
      setError(getApiErrorMessage(err, "Sign-in failed. Please try again."));
    } finally { setLoading(false); }
  }

  const inputClass =
    "w-full rounded-lg px-3 py-2.5 text-sm outline-none focus:ring-2 focus:ring-orange-500/40 transition-all";
  const inputStyle = { background: inputBg, border: `1px solid ${inputBdr}`, color: inputTxt };

  return (
    <div className="w-full max-w-md">
      <div className="rounded-2xl border p-8 space-y-6"
        style={{ background: glassBg, backdropFilter: "blur(20px)", WebkitBackdropFilter: "blur(20px)", borderColor: glassBdr, boxShadow: dark ? "0 8px 32px rgba(0,0,0,0.4)" : "0 8px 32px rgba(9,20,38,0.10)" }}>

        <div>
          <h2 className="text-2xl font-bold" style={{ color: textPri }}>Sign in</h2>
          <p className="text-sm mt-1" style={{ color: textMuted }}>Welcome back to Digital Mehandis</p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4" noValidate={false}>
          <div>
            <label htmlFor="login-email" className="block text-xs font-semibold uppercase tracking-wide mb-1.5" style={{ color: textFaint }}>Email</label>
            <input
              id="login-email"
              type="email"
              autoComplete="email"
              autoFocus
              required
              placeholder="you@example.com"
              className={inputClass}
              style={inputStyle}
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />
          </div>

          <div>
            <label htmlFor="login-password" className="block text-xs font-semibold uppercase tracking-wide mb-1.5" style={{ color: textFaint }}>Password</label>
            <div className="relative">
              <input
                id="login-password"
                type={showPassword ? "text" : "password"}
                autoComplete="current-password"
                required
                placeholder="Your password"
                className={`${inputClass} pr-11`}
                style={inputStyle}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
              <button
                type="button"
                onClick={() => setShowPassword((v) => !v)}
                aria-label={showPassword ? "Hide password" : "Show password"}
                className="absolute right-2 top-1/2 -translate-y-1/2 p-1.5"
                style={{ color: textMuted }}
              >
                {showPassword ? <EyeOff size={17} /> : <Eye size={17} />}
              </button>
            </div>
          </div>

          {error && (
            <p role="alert" className="text-sm rounded-lg px-3 py-2" style={{ color: "#eb6905", background: "rgba(235,105,5,0.10)" }}>
              {error}
            </p>
          )}

          <button type="submit" disabled={loading}
            className="w-full font-semibold py-3 rounded-lg text-white transition-all hover:scale-[1.02] disabled:opacity-50"
            style={{ background: "#eb6905", boxShadow: "0 4px 20px rgba(235,105,5,0.35)" }}>
            {loading ? "Signing in…" : "Sign In"}
          </button>
        </form>

        <p className="text-sm text-center" style={{ color: textMuted }}>
          No account?{" "}
          <Link href="/auth/register" className="font-semibold hover:underline" style={{ color: "#eb6905" }}>Create one — it takes a minute</Link>
        </p>
      </div>
    </div>
  );
}
