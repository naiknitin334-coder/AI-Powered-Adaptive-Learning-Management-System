import { FormEvent, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { ArrowLeft, Hexagon, KeyRound, Mail, User } from "lucide-react";
import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";

export default function AuthPage() {
  const [params] = useSearchParams();
  const initialMode = params.get("mode") === "register" ? "register" : "login";
  const [mode, setMode] = useState<"login" | "register" | "forgot" | "reset">(initialMode);
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [resetToken, setResetToken] = useState("");
  const [devTokenHint, setDevTokenHint] = useState("");
  const [busy, setBusy] = useState(false);

  const { login, register } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    try {
      if (mode === "login") {
        await login(email, password);
        showToast("Welcome back to SmartHire AI!", "success");
        navigate("/dashboard");
      } else if (mode === "register") {
        await register(fullName, email, password);
        showToast("Account created! Set your target role & skills in Profile.", "success");
        navigate("/profile");
      } else if (mode === "forgot") {
        const res = await api.post<{ message: string; dev_reset_token?: string }>("/auth/forgot-password", { email });
        showToast(res.message, "info");
        if (res.dev_reset_token) {
          setDevTokenHint(res.dev_reset_token);
          setResetToken(res.dev_reset_token);
          setMode("reset");
        }
      } else if (mode === "reset") {
        await api.post("/auth/reset-password", { email, reset_token: resetToken, new_password: password });
        showToast("Password reset successful. Please sign in.", "success");
        setMode("login");
      }
    } catch (err: any) {
      showToast(err.message, "error");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-[#F7F4EF] dark:bg-[#070B14] px-4 py-12">
      <div className="w-full max-w-md">
        <Link to="/" className="inline-flex items-center gap-1.5 text-sm text-slate-500 hover:text-[#F46049] mb-6">
          <ArrowLeft className="h-4 w-4" /> Back to Home
        </Link>

        <div className="saas-card p-8 shadow-2xl">
          <div className="flex items-center gap-3 mb-6">
            <div className="h-10 w-10 rounded-xl bg-gradient-to-br from-[#F46049] to-[#FB856B] flex items-center justify-center text-white shadow-glow">
              <Hexagon className="h-5 w-5" />
            </div>
            <div>
              <h1 className="font-serif text-2xl font-semibold">
                {mode === "login" && "Sign in to SmartHire.AI"}
                {mode === "register" && "Create Student Account"}
                {mode === "forgot" && "Recover Password"}
                {mode === "reset" && "Set New Password"}
              </h1>
              <p className="text-xs text-slate-500 dark:text-slate-400">Discover. Match. Prepare. Get Hired.</p>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-1 p-1 rounded-xl bg-slate-100 dark:bg-[#080C16] mb-6 text-xs font-semibold">
            <button
              type="button"
              onClick={() => setMode("login")}
              className={`py-2 rounded-lg transition ${mode === "login" ? "bg-white dark:bg-[#141D2F] shadow text-[#F46049]" : "text-slate-500"}`}
            >
              Sign In
            </button>
            <button
              type="button"
              onClick={() => setMode("register")}
              className={`py-2 rounded-lg transition ${mode === "register" ? "bg-white dark:bg-[#141D2F] shadow text-[#F46049]" : "text-slate-500"}`}
            >
              Register
            </button>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            {mode === "register" && (
              <div>
                <label className="block text-xs font-medium text-slate-600 dark:text-slate-300 mb-1.5">Full Name</label>
                <div className="relative">
                  <User className="h-4 w-4 text-slate-400 absolute left-3.5 top-3" />
                  <input
                    type="text"
                    required
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="e.g. Aarav Sharma"
                    className="saas-input pl-10"
                  />
                </div>
              </div>
            )}

            <div>
              <label className="block text-xs font-medium text-slate-600 dark:text-slate-300 mb-1.5">Email Address</label>
              <div className="relative">
                <Mail className="h-4 w-4 text-slate-400 absolute left-3.5 top-3" />
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="student@college.edu"
                  className="saas-input pl-10"
                />
              </div>
            </div>

            {mode === "reset" && (
              <div>
                <label className="block text-xs font-medium text-slate-600 dark:text-slate-300 mb-1.5">Reset Token</label>
                <input
                  type="text"
                  required
                  value={resetToken}
                  onChange={(e) => setResetToken(e.target.value)}
                  className="saas-input"
                />
                {devTokenHint && (
                  <p className="mt-1 text-[11px] text-emerald-500">Dev reset token pre-filled for local testing.</p>
                )}
              </div>
            )}

            {mode !== "forgot" && (
              <div>
                <label className="block text-xs font-medium text-slate-600 dark:text-slate-300 mb-1.5">
                  {mode === "reset" ? "New Password" : "Password"}
                </label>
                <div className="relative">
                  <KeyRound className="h-4 w-4 text-slate-400 absolute left-3.5 top-3" />
                  <input
                    type="password"
                    required
                    minLength={6}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Minimum 6 characters"
                    className="saas-input pl-10"
                  />
                </div>
              </div>
            )}

            <button type="submit" disabled={busy} className="btn-primary w-full py-3">
              {busy
                ? "Please wait..."
                : mode === "login"
                ? "Sign In"
                : mode === "register"
                ? "Create Account"
                : mode === "forgot"
                ? "Generate Reset Token"
                : "Reset Password"}
            </button>
          </form>

          <div className="mt-4 text-center text-xs">
            {mode === "login" ? (
              <button type="button" onClick={() => setMode("forgot")} className="text-[#F46049] hover:underline">
                Forgot password?
              </button>
            ) : (
              <button type="button" onClick={() => setMode("login")} className="text-[#F46049] hover:underline">
                Back to Sign In
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
