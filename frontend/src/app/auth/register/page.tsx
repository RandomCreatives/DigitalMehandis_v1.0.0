"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { Eye, EyeOff } from "lucide-react";
import { useAuthStore } from "@/store/authStore";
import { getApiErrorMessage } from "@/lib/api";
import { useTheme } from "@/components/ThemeProvider";

const ROLES = [
  { value: "QS_PROFESSIONAL", label: "Quantity Surveyor / QS Professional" },
  { value: "STUDENT", label: "Student" },
  { value: "CONTRACTOR", label: "Contractor" },
];

export default function RegisterPage() {
  const router   = useRouter();
  const register = useAuthStore((s) => s.register);
  const { theme } = useTheme();
  const dark = theme === "dark";

  const [form, setForm] = useState({ email: "", password: "", full_name: "", organization: "", role: "QS_PROFESSIONAL" });
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError]     = useState("");
  const [loading, setLoading] = useState(false);

  const glassBg  = dark ? "rgba(255,255,255,0.05)" : "rgba(255,255,255,0.85)";
  const glassBdr = dark ? "rgba(255,255,255,0.10)" : "rgba(9,20,38,0.12)";
  const textPri  = dark ? "#ffffff"                : "#091426";
  const textMuted= dark ? "rgba(255,255,255,0.55)" : "rgba(9,20,38,0.60)";
  const textFaint= dark ? "rgba(255,255,255,0.35)" : "rgba(9,20,38,0.40)";
  const inputBg  = dark ? "rgba(255,255,255,0.06)" : "rgba(255,255,255,0.95)";
  const inputBdr = dark ? "rgba(255,255,255,0.12)" : "rgba(9,20,38,0.15)";
  const inputTxt = dark ? "rgba(255,255,255,0.85)" : "#091426";

  function update(field: string, value: string) { setForm((f) => ({ ...f, [field]: value })); }

  const passwordChecks = {
    length: form.password.length >= 8,
    letter: /[A-Za-z]/.test(form.password),
    number: /\d/.test(form.password),
  };
  const passwordValid = passwordChecks.length && passwordChecks.letter && passwordChecks.number;

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault(); setError("");

    const email = form.email.trim().toLowerCase();
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
      setError("Please enter a valid email address.");
      return;
    }
    if (!passwordValid) {
      setError("Your password needs at least 8 characters, including a letter and a number.");
      return;
    }

    setLoading(true);
    try {
      await register({
        email,
        password: form.password,
        full_name: form.full_name.trim() || undefined,
        organization: form.organization.trim() || undefined,
        role: form.role,
      });
      router.push("/dashboard");
      router.refresh();
    } catch (err) {
      setError(getApiErrorMessage(err, "Registration failed. Please try again."));
    } finally { setLoading(false); }
  }

  const inputClass =
    "w-full rounded-lg px-3 py-2.5 text-sm outline-none focus:ring-2 focus:ring-orange-500/40 transition-all";
  const inputStyle = { background: inputBg, border: `1px solid ${inputBdr}`, color: inputTxt };
  const labelStyle = { color: textFaint };

  const textFields = [
    { label: "Full Name (optional)", field: "full_name", type: "text", required: false, auto: "name", placeholder: "Your name" },
    { label: "Email", field: "email", type: "email", required: true, auto: "email", placeholder: "you@example.com" },
    { label: "Organization (optional)", field: "organization", type: "text", required: false, auto: "organization", placeholder: "Company or university" },
  ];

  return (
    <div className="w-full max-w-md">
      <div className="rounded-2xl border p-8 space-y-6"
        style={{ background: glassBg, backdropFilter: "blur(20px)", WebkitBackdropFilter: "blur(20px)", borderColor: glassBdr, boxShadow: dark ? "0 8px 32px rgba(0,0,0,0.4)" : "0 8px 32px rgba(9,20,38,0.10)" }}>

        <div>
          <h2 className="text-2xl font-bold" style={{ color: textPri }}>Create Account</h2>
          <p className="text-sm mt-1" style={{ color: textMuted }}>Join Digital Mehandis — it&apos;s free</p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          {textFields.map(({ label, field, type, required, auto, placeholder }) => (
            <div key={field}>
              <label htmlFor={`register-${field}`} className="block text-xs font-semibold uppercase tracking-wide mb-1.5" style={labelStyle}>{label}</label>
              <input
                id={`register-${field}`}
                type={type} required={required} autoComplete={auto} placeholder={placeholder}
                className={inputClass}
                style={inputStyle}
                value={form[field as keyof typeof form]}
                onChange={(e) => update(field, e.target.value)}
              />
            </div>
          ))}

          <div>
            <label htmlFor="register-role" className="block text-xs font-semibold uppercase tracking-wide mb-1.5" style={labelStyle}>I am a…</label>
            <select id="register-role" className={inputClass} style={inputStyle} value={form.role} onChange={(e) => update("role", e.target.value)}>
              {ROLES.map((r) => <option key={r.value} value={r.value}>{r.label}</option>)}
            </select>
          </div>

          <div>
            <label htmlFor="register-password" className="block text-xs font-semibold uppercase tracking-wide mb-1.5" style={labelStyle}>Password</label>
            <div className="relative">
              <input
                id="register-password"
                type={showPassword ? "text" : "password"}
                autoComplete="new-password" required placeholder="Create a password"
                className={`${inputClass} pr-11`}
                style={inputStyle}
                value={form.password}
                onChange={(e) => update("password", e.target.value)}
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
            <div className="text-xs mt-1.5 space-y-0.5" style={{ color: textFaint }}>
              <p style={{ color: passwordChecks.length ? "#22c55e" : undefined }}>{passwordChecks.length ? "✓" : "•"} At least 8 characters</p>
              <p style={{ color: passwordChecks.letter && passwordChecks.number ? "#22c55e" : undefined }}>{passwordChecks.letter && passwordChecks.number ? "✓" : "•"} Include a letter and a number</p>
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
            {loading ? "Creating account…" : "Create Account"}
          </button>
        </form>

        <p className="text-sm text-center" style={{ color: textMuted }}>
          Already have an account?{" "}
          <Link href="/auth/login" className="font-semibold hover:underline" style={{ color: "#eb6905" }}>Sign in</Link>
        </p>
      </div>
    </div>
  );
}
