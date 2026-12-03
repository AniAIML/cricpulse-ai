"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import { apiFetch } from "@/lib/api";
import { useApp } from "@/context/AppContext";

export default function AuthPortalPage() {
  const router = useRouter();
  const { loginWithToken } = useApp();
  const [mode, setMode] = useState<"login" | "register" | "forgot">("login");

  const [email, setEmail] = useState("");
  const [username, setUsername] = useState("");
  const [fullName, setFullName] = useState("");
  const [password, setPassword] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setMessage(null);
    try {
      if (mode === "login") {
        const res = await apiFetch("/api/v1/auth/login", {
          method: "POST",
          body: JSON.stringify({ email_or_username: email, password }),
        });
        loginWithToken(res.access_token, res.user);
        router.push("/profile");
      } else if (mode === "register") {
        const res = await apiFetch("/api/v1/auth/register", {
          method: "POST",
          body: JSON.stringify({ email, username, full_name: fullName, password }),
        });
        loginWithToken(res.access_token, res.user);
        router.push("/profile");
      } else {
        const res = await apiFetch("/api/v1/auth/forgot-password", {
          method: "POST",
          body: JSON.stringify({ email }),
        });
        setMessage(res.message);
      }
    } catch (err: any) {
      setError(err.message);
    }
  };

  return (
    <div className="max-w-md mx-auto pulse-card p-6 sm:p-8 space-y-5 my-8">
      <div className="flex gap-2">
        {(["login", "register", "forgot"] as const).map((m) => (
          <button
            key={m}
            type="button"
            onClick={() => setMode(m)}
            className={`flex-1 py-2 rounded-lg text-xs font-extrabold uppercase ${
              mode === m ? "bg-sky-500 text-white" : "bg-slate-100 dark:bg-slate-900"
            }`}
          >
            {m === "forgot" ? "Reset" : m}
          </button>
        ))}
      </div>

      <div>
        <h1 className="text-xl font-black">
          {mode === "login"
            ? "Sign in to CricPulse AI"
            : mode === "register"
              ? "Create Your Free Cricket ID"
              : "Reset Password"}
        </h1>
        <p className="text-xs text-slate-400 mt-1">
          Demo Accounts: <code>fan@cricpulse.ai</code> / <code>Fan@CricPulse2026</code> · Admin: <code>admin@cricpulse.ai</code> / <code>Admin@CricPulse2026</code>
        </p>
      </div>

      {error && (
        <div className="p-3 rounded-lg bg-rose-500/15 border border-rose-500/40 text-xs text-rose-400">
          {error}
        </div>
      )}
      {message && (
        <div className="p-3 rounded-lg bg-emerald-500/15 border border-emerald-500/40 text-xs text-emerald-400">
          {message}
        </div>
      )}

      <form onSubmit={handleSubmit} className="space-y-3 text-xs">
        <input
          type="text"
          required
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          placeholder={mode === "login" ? "Email or Username" : "Email Address"}
          className="w-full px-3.5 py-2.5 rounded-xl bg-slate-100 dark:bg-slate-900 border border-slate-700"
        />
        {mode === "register" && (
          <>
            <input
              type="text"
              required
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder="Username"
              className="w-full px-3.5 py-2.5 rounded-xl bg-slate-100 dark:bg-slate-900 border border-slate-700"
            />
            <input
              type="text"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              placeholder="Full Name"
              className="w-full px-3.5 py-2.5 rounded-xl bg-slate-100 dark:bg-slate-900 border border-slate-700"
            />
          </>
        )}
        {mode !== "forgot" && (
          <input
            type="password"
            required
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="Password"
            className="w-full px-3.5 py-2.5 rounded-xl bg-slate-100 dark:bg-slate-900 border border-slate-700"
          />
        )}
        <button type="submit" className="w-full btn-electric py-3 rounded-xl text-xs">
          {mode === "login" ? "Sign In" : mode === "register" ? "Create Account" : "Send Reset Link"}
        </button>
      </form>
    </div>
  );
}
