"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { Bell, CheckCircle2, Crown } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useApp } from "@/context/AppContext";

export default function UserProfileAndPersonalizationPage() {
  const { user, refreshUser, language, setLanguage, theme, setTheme, favoriteTeams, toggleFavoriteTeam } = useApp();
  const [teams, setTeams] = useState<any[]>([]);
  const [plans, setPlans] = useState<any[]>([]);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);

  useEffect(() => {
    apiFetch("/api/v1/teams").then((d) => setTeams(d.teams || []));
    apiFetch("/api/v1/subscriptions/plans").then((d) => setPlans(d.plans || []));
  }, []);

  if (!user) {
    return (
      <div className="pulse-card p-8 text-center space-y-3 max-w-lg mx-auto my-8">
        <h1 className="text-xl font-black">Personalize Your CricPulse AI Experience</h1>
        <p className="text-xs text-slate-400">
          Sign in to sync favorite teams, language (English / हिन्दी / বাংলা), notification alerts, and AI entitlements.
        </p>
        <Link href="/login" className="btn-electric px-5 py-2.5 rounded-xl text-xs inline-block">
          Sign In / Register
        </Link>
      </div>
    );
  }

  const switchPlan = async (tier: string) => {
    await apiFetch("/api/v1/subscriptions/upgrade-preview", {
      method: "POST",
      body: JSON.stringify({ tier }),
    });
    await refreshUser();
    setSavedMsg(`Entitlement switched to ${tier} tier (preview mode — $0 charged).`);
  };

  const enableBrowserNotifications = async () => {
    if (typeof window !== "undefined" && "Notification" in window) {
      const perm = await Notification.requestPermission();
      setSavedMsg(`Browser Web Notification permission: ${perm}`);
    }
  };

  return (
    <div className="space-y-6">
      <div className="pulse-card p-6 flex flex-wrap items-center justify-between gap-4">
        <div>
          <span className="px-2.5 py-0.5 rounded bg-sky-500/15 text-sky-400 text-xs font-extrabold">
            {user.role} · {user.subscription?.tier} TIER
          </span>
          <h1 className="text-2xl font-black mt-1">{user.full_name || user.username}</h1>
          <p className="text-xs text-slate-400">{user.email} · Daily AI Quota: {user.subscription?.ai_daily_limit}</p>
        </div>
        <button
          type="button"
          onClick={() => void enableBrowserNotifications()}
          className="btn-turf px-4 py-2 rounded-xl text-xs flex items-center gap-1.5"
        >
          <Bell className="w-4 h-4" /> Enable Web Match Alerts
        </button>
      </div>

      {savedMsg && (
        <div className="p-3 rounded-xl bg-emerald-500/15 border border-emerald-500/40 text-xs text-emerald-400 flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4" /> {savedMsg}
        </div>
      )}

      {/* Language & Theme Preferences */}
      <div className="pulse-card p-5 grid sm:grid-cols-2 gap-4 text-xs">
        <div>
          <div className="font-bold mb-2">Preferred Language</div>
          <div className="flex gap-2">
            {(["en", "hi", "bn"] as const).map((l) => (
              <button
                key={l}
                type="button"
                onClick={() => setLanguage(l)}
                className={`px-3.5 py-2 rounded-lg font-bold ${
                  language === l ? "bg-sky-500 text-white" : "bg-slate-100 dark:bg-slate-900"
                }`}
              >
                {l.toUpperCase()}
              </button>
            ))}
          </div>
        </div>

        <div>
          <div className="font-bold mb-2">Appearance Theme</div>
          <div className="flex gap-2">
            {(["dark", "light", "system"] as const).map((th) => (
              <button
                key={th}
                type="button"
                onClick={() => setTheme(th)}
                className={`px-3.5 py-2 rounded-lg font-bold capitalize ${
                  theme === th ? "bg-emerald-500 text-white" : "bg-slate-100 dark:bg-slate-900"
                }`}
              >
                {th}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Favorite Teams Picker */}
      <div className="pulse-card p-5 space-y-3">
        <h2 className="text-sm font-extrabold">Favorite Teams</h2>
        <div className="flex flex-wrap gap-2">
          {teams.map((tm) => {
            const active = favoriteTeams.includes(tm.id);
            return (
              <button
                key={tm.id}
                type="button"
                onClick={() => void toggleFavoriteTeam(tm.id)}
                className={`px-3 py-1.5 rounded-xl text-xs font-bold border transition ${
                  active
                    ? "bg-amber-500/20 border-amber-400 text-amber-300"
                    : "bg-slate-100 dark:bg-slate-900 border-slate-700"
                }`}
              >
                {active ? "★ " : ""}{tm.name}
              </button>
            );
          })}
        </div>
      </div>

      {/* Modular Subscription Entitlements (Future-Ready Monetization) */}
      <div className="space-y-3">
        <h2 className="text-base font-extrabold flex items-center gap-2">
          <Crown className="w-4 h-4 text-amber-400" /> Modular Subscription Tiers (Entitlements Preview)
        </h2>
        <div className="grid md:grid-cols-3 gap-4">
          {plans.map((pl) => {
            const current = user.subscription?.tier === pl.tier;
            return (
              <div key={pl.tier} className="pulse-card p-5 flex flex-col justify-between space-y-4">
                <div className="space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="font-black text-base text-sky-400">{pl.tier}</span>
                    <span className="font-mono font-bold text-sm">₹{pl.price_inr}/mo</span>
                  </div>
                  <ul className="space-y-1.5 text-xs text-slate-500 dark:text-slate-300 list-disc pl-4">
                    {pl.features.map((f: string) => (
                      <li key={f}>{f}</li>
                    ))}
                  </ul>
                </div>
                <button
                  type="button"
                  disabled={current}
                  onClick={() => void switchPlan(pl.tier)}
                  className={`w-full py-2 rounded-xl text-xs font-bold ${
                    current ? "bg-emerald-500/20 text-emerald-400" : "btn-electric"
                  }`}
                >
                  {current ? "Current Active Tier" : `Preview ${pl.tier}`}
                </button>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
