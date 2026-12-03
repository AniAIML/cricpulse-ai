"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  AlertCircle,
  ArrowRight,
  Bot,
  Flame,
  Newspaper,
  Radio,
  RefreshCw,
  Search,
  Sparkles,
  Trophy,
  Users,
  Zap,
} from "lucide-react";
import MatchCard from "@/components/MatchCard";
import { apiFetch } from "@/lib/api";
import { useApp } from "@/context/AppContext";

type FeedFilter = "ALL" | "LIVE" | "UPCOMING" | "COMPLETED";

export default function HomeDashboardPage() {
  const { t, language } = useApp();
  const [data, setData] = useState<any | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [feedFilter, setFeedFilter] = useState<FeedFilter>("ALL");

  // Live AWS Bedrock Quick Verdict inside Hero
  const [bedrockVerdict, setBedrockVerdict] = useState<{
    loading: boolean;
    reply: string | null;
    provider: string | null;
  }>({ loading: false, reply: null, provider: null });

  const [searchQ, setSearchQ] = useState("");
  const [searchRes, setSearchRes] = useState<any | null>(null);

  const loadDashboard = (forceRefresh = false) => {
    if (forceRefresh) setRefreshing(true);
    else setLoading(true);

    apiFetch(`/api/v1/home${forceRefresh ? "?refresh=true" : ""}`)
      .then((res) => {
        setData(res);
        setError(null);
      })
      .catch((err) => setError(err.message))
      .finally(() => {
        setLoading(false);
        setRefreshing(false);
      });
  };

  useEffect(() => {
    loadDashboard(false);
  }, []);

  useEffect(() => {
    if (searchQ.trim().length < 2) {
      setSearchRes(null);
      return;
    }
    const timer = setTimeout(() => {
      apiFetch(`/api/v1/search?q=${encodeURIComponent(searchQ.trim())}`)
        .then((r) => setSearchRes(r))
        .catch(() => setSearchRes(null));
    }, 220);
    return () => clearTimeout(timer);
  }, [searchQ]);

  const triggerLiveBedrockAnalysis = async (matchId: string) => {
    if (!matchId || bedrockVerdict.loading) return;
    setBedrockVerdict({ loading: true, reply: null, provider: null });
    try {
      const res = await apiFetch("/api/v1/ai/match-analysis", {
        method: "POST",
        body: JSON.stringify({ match_id: matchId, language }),
      });
      setBedrockVerdict({
        loading: false,
        reply: res.reply,
        provider: res.provider_used,
      });
    } catch (err: any) {
      setBedrockVerdict({
        loading: false,
        reply: `Unable to fetch AI analysis: ${err.message}`,
        provider: null,
      });
    }
  };

  if (loading) {
    return (
      <div className="space-y-6 animate-pulse">
        <div className="h-14 rounded-2xl bg-slate-200 dark:bg-white/5" />
        <div className="h-72 rounded-3xl bg-slate-200 dark:bg-white/5" />
        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-5">
          {[1, 2, 3, 4, 5, 6].map((n) => (
            <div key={n} className="h-56 rounded-2xl bg-slate-200 dark:bg-white/5" />
          ))}
        </div>
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="pulse-card p-10 text-center space-y-3">
        <AlertCircle className="w-10 h-10 text-rose-500 mx-auto" />
        <h2 className="text-xl font-bold">Unable to connect to CricPulse AI Telemetry</h2>
        <p className="text-xs text-slate-400">{error || "Backend API unreachable."}</p>
        <button
          type="button"
          onClick={() => loadDashboard(true)}
          className="btn-electric px-5 py-2 rounded-xl text-xs"
        >
          Retry Connection
        </button>
      </div>
    );
  }

  const liveMatches: any[] = data.live_matches || [];
  const upcomingMatches: any[] = data.upcoming_matches || [];
  const completedMatches: any[] = data.completed_matches || [];
  const allCombined = [...liveMatches, ...completedMatches, ...upcomingMatches];
  const heroMatch = liveMatches[0] || data.featured_matches?.[0] || allCombined[0];

  const filteredMatches =
    feedFilter === "LIVE"
      ? liveMatches
      : feedFilter === "UPCOMING"
        ? upcomingMatches
        : feedFilter === "COMPLETED"
          ? completedMatches
          : allCombined;

  return (
    <div className="space-y-8 pb-6">
      {/* 1. BROADCAST LIVE SCORE TICKER RIBBON */}
      <div className="flex items-center gap-3">
        <div className="hidden sm:flex items-center gap-1.5 px-3 py-2 rounded-xl bg-[#ff3366]/15 border border-[#ff3366]/40 text-[#ff3366] text-[11px] font-black uppercase tracking-wider shrink-0">
          <Radio className="w-3.5 h-3.5 animate-pulse" />
          {data.provider_mode?.is_demo ? "DEMO FEED" : "LIVE WIRE"}
        </div>

        <div className="flex-1 flex items-center gap-2.5 overflow-x-auto no-scrollbar py-1">
          {allCombined.slice(0, 12).map((m: any) => (
            <Link
              key={`tick-${m.id}`}
              href={`/matches/${m.id}`}
              className="shrink-0 px-3.5 py-2 rounded-xl bg-white/80 dark:bg-white/[0.04] hover:border-cyan-400/50 border border-slate-200/80 dark:border-white/10 flex items-center gap-3 text-xs transition"
            >
              <span
                className={`w-2 h-2 rounded-full ${
                  m.status === "LIVE"
                    ? "bg-[#ff3366] animate-ping"
                    : m.status === "COMPLETED"
                      ? "bg-emerald-400"
                      : "bg-sky-400"
                }`}
              />
              <span className="font-extrabold">{m.home_team?.code}</span>
              <span className="font-mono text-slate-500 dark:text-slate-300">
                {m.home_team?.score !== "Yet to bat" ? m.home_team?.score : "vs"}
              </span>
              <span className="font-extrabold">{m.away_team?.code}</span>
              {m.away_team?.score !== "Yet to bat" && (
                <span className="font-mono text-slate-500 dark:text-slate-300">
                  {m.away_team?.score}
                </span>
              )}
            </Link>
          ))}
        </div>

        <button
          type="button"
          onClick={() => loadDashboard(true)}
          disabled={refreshing}
          title="Sync Latest Live Cricket Scores"
          className="p-2.5 rounded-xl bg-white/80 dark:bg-white/[0.05] border border-slate-200 dark:border-white/10 hover:border-cyan-400/50 text-cyan-400 shrink-0 transition"
        >
          <RefreshCw className={`w-4 h-4 ${refreshing ? "animate-spin" : ""}`} />
        </button>
      </div>

      {/* 2. STADIUM CENTERPIECE HERO + LIVE AWS BEDROCK ANALYST BENTO */}
      <section className="grid lg:grid-cols-12 gap-5 items-stretch">
        {/* Left 8 Cols: Featured Broadcast Match Arena */}
        {heroMatch && (
          <div className="lg:col-span-8 stadium-hero rounded-3xl p-6 sm:p-8 text-white flex flex-col justify-between gap-6 relative overflow-hidden">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-2.5">
                {heroMatch.status === "LIVE" ? (
                  <span className="live-pill px-3 py-1 rounded-full text-[11px] font-black tracking-wider flex items-center gap-1.5">
                    <span className="w-2 h-2 rounded-full bg-[#ff3366] animate-ping" />
                    LIVE MATCH ARENA
                  </span>
                ) : (
                  <span className="px-3 py-1 rounded-full text-[11px] font-black bg-cyan-500/20 text-cyan-300 border border-cyan-400/30">
                    FEATURED SHOWCASE · {heroMatch.status}
                  </span>
                )}
                <span className="text-xs font-bold text-cyan-300/90">
                  {heroMatch.tournament?.name || heroMatch.format}
                </span>
              </div>

              <span className="text-xs text-slate-300 font-mono">
                {heroMatch.venue} · {heroMatch.format}
              </span>
            </div>

            {/* Giant Symmetrical Team Scoreboard Duel */}
            <div className="grid sm:grid-cols-11 gap-4 items-center py-2">
              {/* Home Team */}
              <div className="sm:col-span-5 flex items-center gap-4">
                <div
                  className="w-16 h-16 rounded-2xl flex items-center justify-center font-display font-black text-xl shadow-xl border border-white/20 shrink-0"
                  style={{
                    background: `linear-gradient(135deg, ${heroMatch.home_team?.primary_color || "#00D9F5"}, #0284C7)`,
                  }}
                >
                  {heroMatch.home_team?.code}
                </div>
                <div className="min-w-0">
                  <div className="text-sm text-slate-300 font-semibold truncate">
                    {heroMatch.home_team?.name}
                  </div>
                  <div className="font-mono font-black text-2xl sm:text-3xl tracking-tight mt-0.5">
                    {heroMatch.home_team?.score}
                  </div>
                  {heroMatch.home_team?.overs !== "-" && (
                    <div className="font-mono text-xs text-cyan-300">
                      ({heroMatch.home_team?.overs} overs)
                    </div>
                  )}
                </div>
              </div>

              {/* Center VS Lightning */}
              <div className="sm:col-span-1 flex justify-center">
                <div className="w-10 h-10 rounded-full bg-white/10 border border-white/20 flex items-center justify-center font-display font-black text-xs text-emerald-300">
                  VS
                </div>
              </div>

              {/* Away Team */}
              <div className="sm:col-span-5 flex sm:flex-row-reverse items-center gap-4 sm:text-right">
                <div
                  className="w-16 h-16 rounded-2xl flex items-center justify-center font-display font-black text-xl shadow-xl border border-white/20 shrink-0"
                  style={{
                    background: `linear-gradient(135deg, ${heroMatch.away_team?.primary_color || "#00F5A0"}, #059669)`,
                  }}
                >
                  {heroMatch.away_team?.code}
                </div>
                <div className="min-w-0">
                  <div className="text-sm text-slate-300 font-semibold truncate">
                    {heroMatch.away_team?.name}
                  </div>
                  <div className="font-mono font-black text-2xl sm:text-3xl tracking-tight mt-0.5">
                    {heroMatch.away_team?.score}
                  </div>
                  {heroMatch.away_team?.overs !== "-" && (
                    <div className="font-mono text-xs text-emerald-300">
                      ({heroMatch.away_team?.overs} overs)
                    </div>
                  )}
                </div>
              </div>
            </div>

            {/* Win Probability Tug-of-War Gauge */}
            <div className="space-y-2 bg-white/[0.04] p-4 rounded-2xl border border-white/10">
              <div className="flex items-center justify-between text-xs font-bold">
                <span className="text-cyan-300">
                  {heroMatch.home_team?.name} · {heroMatch.home_win_prob ?? 50}%
                </span>
                <span className="text-[11px] uppercase tracking-widest text-slate-400">
                  Live AI Win Probability
                </span>
                <span className="text-emerald-300">
                  {heroMatch.away_win_prob ?? 50}% · {heroMatch.away_team?.name}
                </span>
              </div>
              <div className="h-2.5 w-full rounded-full bg-slate-900 overflow-hidden flex p-0.5">
                <div
                  className="h-full rounded-l-full bg-gradient-to-r from-cyan-400 to-sky-500 transition-all duration-500"
                  style={{ width: `${heroMatch.home_win_prob ?? 50}%` }}
                />
                <div
                  className="h-full rounded-r-full bg-gradient-to-r from-emerald-500 to-[#00F5A0] transition-all duration-500"
                  style={{ width: `${heroMatch.away_win_prob ?? 50}%` }}
                />
              </div>
            </div>

            {/* Bottom Action & Status Strip */}
            <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
              <div className="text-sm font-bold text-[#00F5A0]">{heroMatch.status_text}</div>
              <div className="flex flex-wrap gap-2.5">
                <Link
                  href={`/matches/${heroMatch.id}`}
                  className="btn-electric px-4 py-2.5 rounded-xl text-xs inline-flex items-center gap-1.5"
                >
                  Full Scorecard & Analytics <ArrowRight className="w-3.5 h-3.5" />
                </Link>
                <button
                  type="button"
                  onClick={() => void triggerLiveBedrockAnalysis(heroMatch.id)}
                  className="btn-turf px-4 py-2.5 rounded-xl text-xs inline-flex items-center gap-1.5"
                >
                  <Sparkles className="w-3.5 h-3.5" />
                  {bedrockVerdict.loading ? "Bedrock Thinking…" : "Instant Bedrock AI Take"}
                </button>
              </div>
            </div>
          </div>
        )}

        {/* Right 4 Cols: AWS Bedrock Intelligence + Global Search Bento */}
        <div className="lg:col-span-4 flex flex-col justify-between gap-4">
          {/* Global Instant Search */}
          <div className="pulse-card p-4 relative z-20">
            <div className="flex items-center gap-2.5 px-3.5 py-2.5 rounded-xl bg-slate-100 dark:bg-white/[0.05] border border-slate-300/70 dark:border-white/10">
              <Search className="w-4 h-4 text-cyan-400 shrink-0" />
              <input
                type="text"
                value={searchQ}
                onChange={(e) => setSearchQ(e.target.value)}
                placeholder={t("searchPlaceholder")}
                className="w-full bg-transparent text-xs sm:text-sm focus:outline-none"
              />
            </div>
            {searchRes && (
              <div className="absolute left-4 right-4 mt-2 pulse-card p-3 space-y-1.5 max-h-64 overflow-y-auto z-40">
                {searchRes.matches?.map((m: any) => (
                  <Link
                    key={m.id}
                    href={`/matches/${m.id}`}
                    onClick={() => setSearchQ("")}
                    className="block px-3 py-2 rounded-lg hover:bg-cyan-500/15 text-xs font-semibold"
                  >
                    🏏 {m.home_team?.code} vs {m.away_team?.code} · {m.status}
                  </Link>
                ))}
                {searchRes.players?.map((p: any) => (
                  <Link
                    key={p.id}
                    href={`/players/${p.id}`}
                    onClick={() => setSearchQ("")}
                    className="block px-3 py-2 rounded-lg hover:bg-cyan-500/15 text-xs"
                  >
                    👤 <strong>{p.name}</strong> · {p.role}
                  </Link>
                ))}
                {searchRes.teams?.map((tm: any) => (
                  <Link
                    key={tm.id}
                    href={`/teams/${tm.id}`}
                    onClick={() => setSearchQ("")}
                    className="block px-3 py-2 rounded-lg hover:bg-cyan-500/15 text-xs"
                  >
                    🛡️ <strong>{tm.name}</strong> ({tm.code})
                  </Link>
                ))}
              </div>
            )}
          </div>

          {/* AWS Bedrock AI Copilot Card */}
          <div className="pulse-card p-5 flex-1 flex flex-col justify-between gap-4 border-emerald-500/30">
            <div className="space-y-2.5">
              <div className="flex items-center justify-between">
                <span className="inline-flex items-center gap-1.5 text-[11px] font-black uppercase tracking-wider text-[#00F5A0]">
                  <Bot className="w-4 h-4" /> AWS Bedrock Cricket Copilot
                </span>
                <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-emerald-500/15 text-emerald-400">
                  {bedrockVerdict.provider || "Nova Lite Ready"}
                </span>
              </div>

              {bedrockVerdict.reply ? (
                <div className="text-xs leading-relaxed max-h-48 overflow-y-auto whitespace-pre-wrap pr-1 text-slate-700 dark:text-slate-200">
                  {bedrockVerdict.reply}
                </div>
              ) : (
                <>
                  <h2 className="font-display font-bold text-base leading-snug">
                    {data.ai_spotlight?.headline}
                  </h2>
                  <p className="text-xs text-slate-500 dark:text-slate-300 leading-relaxed">
                    {data.ai_spotlight?.insight}
                  </p>
                </>
              )}
            </div>

            <div className="flex items-center justify-between gap-2 pt-2 border-t border-slate-200/70 dark:border-white/10">
              <Link
                href={heroMatch ? `/assistant?match=${heroMatch.id}` : "/assistant"}
                className="text-xs font-extrabold text-cyan-400 hover:underline flex items-center gap-1"
              >
                <Zap className="w-3.5 h-3.5" /> Open Full AI Chat (EN / हिं / বাং) →
              </Link>
            </div>
          </div>
        </div>
      </section>

      {/* 3. SEGMENTED MATCH EXPLORER + BROADCAST CARDS */}
      <section className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <Flame className="w-5 h-5 text-[#00D9F5]" />
            <h2 className="text-xl font-bold tracking-tight">Match Arena Feed</h2>
            {!data.provider_mode?.is_demo && (
              <span className="px-2.5 py-0.5 rounded-full text-[10px] font-extrabold bg-emerald-500/15 text-emerald-400 border border-emerald-500/30">
                LIVE CRICAPI CONNECTED
              </span>
            )}
          </div>

          {/* Interactive Filter Pills */}
          <div className="flex flex-wrap gap-1.5 p-1 rounded-2xl bg-slate-200/70 dark:bg-white/[0.04] border border-slate-300/60 dark:border-white/10">
            {(
              [
                ["ALL", `All (${allCombined.length})`],
                ["LIVE", `Live (${liveMatches.length})`],
                ["COMPLETED", `Results (${completedMatches.length})`],
                ["UPCOMING", `Upcoming (${upcomingMatches.length})`],
              ] as const
            ).map(([key, label]) => (
              <button
                key={key}
                type="button"
                onClick={() => setFeedFilter(key)}
                className={`px-3.5 py-1.5 rounded-xl text-xs font-extrabold transition ${
                  feedFilter === key
                    ? "bg-gradient-to-r from-[#00D9F5] to-[#00F5A0] text-slate-950 shadow"
                    : "text-slate-600 dark:text-slate-300 hover:text-white"
                }`}
              >
                {label}
              </button>
            ))}
          </div>
        </div>

        {filteredMatches.length === 0 ? (
          <div className="pulse-card p-10 text-center text-sm text-slate-400">
            No matches currently in this tab — switch to <strong>All</strong> to view active series fixtures and results.
          </div>
        ) : (
          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-5">
            {filteredMatches.slice(0, 12).map((m: any) => (
              <MatchCard key={m.id} match={m} />
            ))}
          </div>
        )}
      </section>

      {/* 4. ACTIVE TOURNAMENTS & SERIES STRIP */}
      <section className="space-y-3">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-bold flex items-center gap-2">
            <Trophy className="w-5 h-5 text-amber-400" /> Active Leagues & International Series
          </h2>
          <Link href="/tournaments" className="text-xs font-bold text-cyan-400 hover:underline">
            Points Tables & Standings →
          </Link>
        </div>
        <div className="grid sm:grid-cols-2 lg:grid-cols-5 gap-3.5">
          {data.tournaments?.slice(0, 5).map((tr: any) => (
            <Link
              key={tr.id}
              href={`/tournaments/${tr.id}`}
              className="pulse-card pulse-card-hover p-4 space-y-2 block"
            >
              <div className="flex items-center justify-between text-[10px] font-extrabold">
                <span className="px-2 py-0.5 rounded-md bg-cyan-500/15 text-cyan-400">
                  {tr.category}
                </span>
                <span className="font-mono text-slate-400">{tr.format}</span>
              </div>
              <div className="font-bold text-sm leading-snug line-clamp-2">{tr.name}</div>
              <div className="text-[11px] text-emerald-400 font-semibold">Explore Series →</div>
            </Link>
          ))}
        </div>
      </section>

      {/* 5. EDITORIAL ANALYSIS + PLAYER INTELLIGENCE */}
      <div className="grid lg:grid-cols-12 gap-6">
        <section className="lg:col-span-7 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-bold flex items-center gap-2">
              <Newspaper className="w-5 h-5 text-cyan-400" /> Tactical Deep-Dives & News
            </h2>
            <Link href="/news" className="text-xs font-bold text-cyan-400 hover:underline">
              Newsroom →
            </Link>
          </div>
          <div className="grid sm:grid-cols-2 gap-4">
            {data.news?.map((n: any) => {
              const title = n[`title_${language}`] || n.title_en;
              const summary = n[`summary_${language}`] || n.summary_en;
              return (
                <Link
                  key={n.id}
                  href="/news"
                  className="pulse-card pulse-card-hover p-5 space-y-2.5 block"
                >
                  <span className="text-[10px] font-black uppercase tracking-wider text-[#00F5A0]">
                    {n.category}
                  </span>
                  <h3 className="font-bold text-sm leading-snug">{title}</h3>
                  <p className="text-xs text-slate-500 dark:text-slate-400 line-clamp-3">
                    {summary}
                  </p>
                </Link>
              );
            })}
          </div>
        </section>

        <section className="lg:col-span-5 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-bold flex items-center gap-2">
              <Users className="w-5 h-5 text-[#00F5A0]" /> Star Player Radar
            </h2>
            <Link href="/compare" className="text-xs font-bold text-cyan-400 hover:underline">
              Compare Players →
            </Link>
          </div>
          <div className="space-y-2.5">
            {data.popular_players?.slice(0, 5).map((p: any) => (
              <Link
                key={p.id}
                href={`/players/${p.id}`}
                className="pulse-card pulse-card-hover p-3.5 flex items-center justify-between gap-3"
              >
                <div className="flex items-center gap-3">
                  <div className="w-11 h-11 rounded-xl bg-gradient-to-br from-cyan-500/25 to-emerald-500/25 border border-cyan-400/30 flex items-center justify-center font-mono font-black text-xs text-cyan-300">
                    #{p.jersey_number || "XI"}
                  </div>
                  <div>
                    <div className="font-bold text-sm">{p.full_name}</div>
                    <div className="text-xs text-slate-400">
                      {p.country} · {p.playing_role}
                    </div>
                  </div>
                </div>
                <span className="text-xs font-extrabold text-cyan-400">Profile →</span>
              </Link>
            ))}
          </div>
        </section>
      </div>
    </div>
  );
}
