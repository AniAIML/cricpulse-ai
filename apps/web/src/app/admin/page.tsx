"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { Shield, ShieldAlert } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useApp } from "@/context/AppContext";

export default function ProtectedAdminConsolePage() {
  const { user } = useApp();
  const [overview, setOverview] = useState<any | null>(null);
  const [users, setUsers] = useState<any[]>([]);
  const [logs, setLogs] = useState<any[]>([]);
  const [newsForm, setNewsForm] = useState({ category: "Match Analysis", title_en: "", summary_en: "" });
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadAdminData = () => {
    Promise.all([
      apiFetch("/api/v1/admin/overview"),
      apiFetch("/api/v1/admin/users"),
      apiFetch("/api/v1/admin/audit-logs"),
    ])
      .then(([ov, us, lg]) => {
        setOverview(ov);
        setUsers(us.users || []);
        setLogs(lg.logs || []);
        setError(null);
      })
      .catch((err) => setError(err.message));
  };

  useEffect(() => {
    if (user?.role === "ADMIN") {
      loadAdminData();
    }
  }, [user]);

  if (!user || user.role !== "ADMIN") {
    return (
      <div className="pulse-card p-8 max-w-lg mx-auto my-10 text-center space-y-3">
        <ShieldAlert className="w-10 h-10 text-rose-500 mx-auto" />
        <h1 className="text-xl font-black">Restricted Admin Console (RBAC)</h1>
        <p className="text-xs text-slate-400">
          Administrator privileges are strictly required to view provider telemetry, user roles, and audit logs.
        </p>
        <Link href="/login" className="btn-electric px-4 py-2 rounded-xl text-xs inline-block">
          Sign In as Admin
        </Link>
      </div>
    );
  }

  const publishNews = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiFetch("/api/v1/admin/news", {
      method: "POST",
      body: JSON.stringify(newsForm),
    });
    setNewsForm({ category: "Match Analysis", title_en: "", summary_en: "" });
    setStatusMsg("Editorial story published and logged in Audit Trail.");
    loadAdminData();
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-black flex items-center gap-2">
          <Shield className="w-6 h-6 text-emerald-400" /> CricPulse AI Admin Console
        </h1>
        <span className="text-xs font-mono text-emerald-400">RBAC: ADMIN VERIFIED</span>
      </div>

      {error && <div className="p-3 rounded-lg bg-rose-500/15 text-xs text-rose-400">{error}</div>}
      {statusMsg && <div className="p-3 rounded-lg bg-emerald-500/15 text-xs text-emerald-400">{statusMsg}</div>}

      {overview && (
        <>
          {/* KPI Metrics */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            {Object.entries(overview.counts).map(([k, v]: [string, any]) => (
              <div key={k} className="pulse-card p-4">
                <div className="text-[11px] uppercase text-slate-400">{k.replace("_", " ")}</div>
                <div className="text-2xl font-black font-mono text-sky-400 mt-1">{v}</div>
              </div>
            ))}
          </div>

          {/* Cricket Data Provider Health Monitor */}
          <div className="pulse-card p-5 space-y-3">
            <h2 className="text-sm font-extrabold uppercase text-sky-400">
              CricketDataProvider Adapters & Health Status
            </h2>
            <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3 text-xs">
              {overview.providers?.map((p: any) => (
                <div key={p.provider} className="p-3.5 rounded-xl bg-slate-100 dark:bg-slate-900 border border-slate-800 space-y-1">
                  <div className="flex items-center justify-between font-bold">
                    <span>{p.provider.toUpperCase()}</span>
                    <span className={p.is_active ? "text-emerald-400" : "text-slate-400"}>
                      {p.status}
                    </span>
                  </div>
                  <div className="text-[11px] text-slate-400">{p.display_name}</div>
                </div>
              ))}
            </div>
          </div>
        </>
      )}

      {/* Editorial Publisher + User Management */}
      <div className="grid lg:grid-cols-2 gap-5">
        <form onSubmit={publishNews} className="pulse-card p-5 space-y-3 text-xs">
          <h2 className="text-sm font-extrabold">Publish Authorized Editorial News</h2>
          <input
            type="text"
            required
            value={newsForm.title_en}
            onChange={(e) => setNewsForm({ ...newsForm, title_en: e.target.value })}
            placeholder="Headline (English)"
            className="w-full px-3 py-2 rounded-lg bg-slate-100 dark:bg-slate-900 border border-slate-700"
          />
          <textarea
            rows={3}
            required
            value={newsForm.summary_en}
            onChange={(e) => setNewsForm({ ...newsForm, summary_en: e.target.value })}
            placeholder="Editorial summary..."
            className="w-full px-3 py-2 rounded-lg bg-slate-100 dark:bg-slate-900 border border-slate-700"
          />
          <button type="submit" className="btn-electric px-4 py-2 rounded-lg">
            Publish Story
          </button>
        </form>

        <div className="pulse-card p-5 space-y-3 text-xs">
          <h2 className="text-sm font-extrabold">Registered Users ({users.length})</h2>
          <div className="space-y-2 max-h-56 overflow-y-auto">
            {users.map((u) => (
              <div key={u.id} className="flex items-center justify-between py-1.5 border-b border-slate-800/40">
                <div>
                  <div className="font-bold">{u.username}</div>
                  <div className="text-slate-400">{u.email}</div>
                </div>
                <span className="px-2 py-0.5 rounded bg-sky-500/15 text-sky-400 font-mono">
                  {u.role} · {u.subscription?.tier}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Audit Logs */}
      <div className="pulse-card p-5 space-y-3 text-xs">
        <h2 className="text-sm font-extrabold">Security & Admin Audit Logs</h2>
        <div className="space-y-1.5 max-h-48 overflow-y-auto font-mono">
          {logs.map((l) => (
            <div key={l.id} className="flex flex-wrap justify-between gap-2 py-1 border-b border-slate-800/40">
              <span>[{l.action}] {l.resource_type}:{l.resource_id}</span>
              <span className="text-slate-400">{l.actor_email}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
