"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  AlertCircle,
  ArrowRight,
  Bot,
  Newspaper,
  Search,
  Sparkles,
  Star,
  Trophy,
  Users,
} from "lucide-react";
import MatchCard from "@/components/MatchCard";
import { apiFetch } from "@/lib/api";
import { useApp } from "@/context/AppContext";

export default function HomeDashboardPage() {
  const { t, language, favoriteTeams } = useApp();
  const [data, setData] = useState<any | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [searchQ, setSearchQ] = useState("");
  const [searchRes, setSearchRes] = useState<any | null>(null);

  useEffect(() => {
    setLoading(true);
    apiFetch("/api/v1/home")
      .then((res) => {
        setData(res);
        setError(null);
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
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

  if (loading) {
    return (
      <div className="space-y-6 animate-pulse">
        <div className="h-32 rounded-2xl bg-slate-200 dark:bg-slate-800/70" />
        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
          {[1, 2, 3].map((n) => (
            <div key={n} className="h-44 rounded-2xl bg-slate-200 dark:bg-slate-800/70" />
          ))}
        </div>
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="pulse-card p-8 text-center space-y-3">
        <AlertCircle className="w-8 h-8 text-rose-500 mx-auto" />
        <h2 className="text-lg font-bold">Unable to load CricPulse AI Dashboard</h2>
        <p className="text-xs text-slate-500">{error || "Backend API unreachable."}</p>
      </div>
    );
  }

  const favMatches = [...(data.live_matches || []), ...(data.upcoming_matches || [])].filter(
    (m) => favoriteTeams.includes(m.home_team?.id) || favoriteTeams.includes(m.away_team?.id)
  );

  return (
    <div className="space-y-8">
      {/* Transparent DEMO MODE Banner when no commercial live cricket API key is set */}
      {data.provider_mode?.is_demo && (
        <div className="px-4 py-2.5 rounded-xl bg-amber-500/10 border border-amber-500/35 text-amber-600 dark:text-amber-300 text-xs font-semibold flex flex-wrap items-center justify-between gap-2">
          <span>{t("demoBanner")}</span>
          <span className="font-mono text-[11px] opacity-80">
            Provider: {data.provider_mode.provider_id.toUpperCase()}
          </span>
        </div>
      )}

      {/* Hero + Global Search + AI Match Spotlight */}
      <section className="pulse-card p-5 sm:p-7 relative overflow-hidden">
        <div className="grid lg:grid-cols-12 gap-6 items-center">
          <div className="lg:col-span-7 space-y-4">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-sky-500/10 border border-sky-500/30 text-sky-500 dark:text-sky-300 text-xs font-bold">
              <Sparkles className="w-3.5 h-3.5" />
              {t("tagline")}
            </div>
            <h1 className="text-2xl sm:text-4xl font-black tracking-tight leading-tight">
              Next-Generation Cricket Telemetry &{" "}
              <span className="brand-gradient-text">Multilingual AI Insights</span>
            </h1>

            {/* Instant Search Bar */}
            <div className="relative max-w-xl">
              <div className="flex items-center gap-2 px-3.5 py-2.5 rounded-xl bg-slate-100 dark:bg-slate-900/90 border border-slate-300 dark:border-slate-700">
                <Search className="w-4 h-4 text-slate-400 shrink-0" />
                <input
                  type="text"
                  value={searchQ}
                  onChange={(e) => setSearchQ(e.target.value)}
                  placeholder={t("searchPlaceholder")}
                  className="w-full bg-transparent text-xs sm:text-sm focus:outline-none"
                />
              </div>
              {searchRes && (
                <div className="absolute left-0 right-0 mt-2 pulse-card p-3 z-30 space-y-2 max-h-72 overflow-y-auto">
                  {searchRes.players?.map((p: any) => (
                    <Link
                      key={p.id}
                      href={`/players/${p.id}`}
                      onClick={() => setSearchQ("")}
                      className="block px-3 py-1.5 rounded-lg hover:bg-sky-500/10 text-xs"
                    >
                      <span className="font-bold">{p.name}</span> · {p.role} ({p.country})
                    </Link>
                  ))}
                  {searchRes.teams?.map((tm: any) => (
                    <Link
                      key={tm.id}
                      href={`/teams/${tm.id}`}
                      onClick={() => setSearchQ("")}
                      className="block px-3 py-1.5 rounded-lg hover:bg-sky-500/10 text-xs"
                    >
                      <span className="font-bold">{tm.name}</span> ({tm.code})
                    </Link>
                  ))}
                  {searchRes.tournaments?.map((tr: any) => (
                    <Link
                      key={tr.id}
                      href={`/tournaments/${tr.id}`}
                      onClick={() => setSearchQ("")}
                      className="block px-3 py-1.5 rounded-lg hover:bg-sky-500/10 text-xs"
                    >
                      <span className="font-bold">{tr.name}</span>
                    </Link>
                  ))}
                </div>
              )}
            </div>
          </div>

          {/* AI Spotlight Card */}
          {data.ai_spotlight && (
            <div className="lg:col-span-5 p-4 sm:p-5 rounded-2xl bg-gradient-to-br from-sky-500/15 via-emerald-500/10 to-transparent border border-sky-500/30 space-y-2.5">
              <div className="text-xs font-extrabold uppercase tracking-wider text-emerald-500 flex items-center gap-1.5">
                <Bot className="w-4 h-4" /> AI Match Pulse
              </div>
              <h2 className="text-sm sm:text-base font-extrabold">{data.ai_spotlight.headline}</h2>
              <p className="text-xs text-slate-600 dark:text-slate-300 leading-relaxed">
                {data.ai_spotlight.insight}
              </p>
              <div className="flex flex-wrap gap-2 pt-1">
                <Link
                  href={`/matches/${data.ai_spotlight.match_id}`}
                  className="btn-electric px-3.5 py-1.5 rounded-lg text-xs inline-flex items-center gap-1"
                >
                  Open Match Centre <ArrowRight className="w-3.5 h-3.5" />
                </Link>
                <Link
                  href={`/assistant?match=${data.ai_spotlight.match_id}`}
                  className="btn-turf px-3.5 py-1.5 rounded-lg text-xs inline-flex items-center gap-1"
                >
                  Ask AI Assistant
                </Link>
              </div>
            </div>
          )}
        </div>
      </section>

      {/* Live Matches */}
      <section className="space-y-3">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-extrabold flex items-center gap-2">
            <span className="w-2.5 h-2.5 rounded-full bg-emerald-500 animate-ping" />
            {t("liveNow")}
          </h2>
          <Link href="/matches" className="text-xs font-bold text-sky-500 hover:underline">
            All Fixtures →
          </Link>
        </div>
        <div className="grid md:grid-cols-2 gap-4">
          {data.live_matches.map((m: any) => (
            <MatchCard key={m.id} match={m} />
          ))}
        </div>
      </section>

      {/* Personalized Favorite Teams Strip */}
      {favMatches.length > 0 && (
        <section className="space-y-3">
          <h2 className="text-base font-extrabold flex items-center gap-2 text-amber-500">
            <Star className="w-4 h-4 fill-current" /> Your Favorite Teams Tracker
          </h2>
          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
            {favMatches.slice(0, 3).map((m: any) => (
              <MatchCard key={`fav-${m.id}`} match={m} />
            ))}
          </div>
        </section>
      )}

      {/* Tournaments Strip */}
      <section className="space-y-3">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-extrabold flex items-center gap-2">
            <Trophy className="w-5 h-5 text-amber-400" /> Major Tournaments & Series
          </h2>
          <Link href="/tournaments" className="text-xs font-bold text-sky-500 hover:underline">
            Standings & Scenarios →
          </Link>
        </div>
        <div className="grid sm:grid-cols-2 lg:grid-cols-5 gap-3">
          {data.tournaments.map((tr: any) => (
            <Link
              key={tr.id}
              href={`/tournaments/${tr.id}`}
              className="pulse-card pulse-card-hover p-4 space-y-1.5 block"
            >
              <div className="flex items-center justify-between text-[10px] font-extrabold">
                <span className="px-2 py-0.5 rounded bg-sky-500/15 text-sky-500">{tr.category}</span>
                <span className="text-slate-400">{tr.format}</span>
              </div>
              <div className="font-extrabold text-sm leading-snug">{tr.short_name}</div>
              <div className="text-xs text-slate-500 dark:text-slate-400 truncate">{tr.name}</div>
            </Link>
          ))}
        </div>
      </section>

      {/* Upcoming & Completed Grid */}
      <div className="grid lg:grid-cols-2 gap-6">
        <section className="space-y-3">
          <h2 className="text-base font-extrabold">{t("upcoming")}</h2>
          <div className="space-y-3">
            {data.upcoming_matches.map((m: any) => (
              <MatchCard key={m.id} match={m} />
            ))}
          </div>
        </section>

        <section className="space-y-3">
          <h2 className="text-base font-extrabold">{t("completed")}</h2>
          <div className="space-y-3">
            {data.completed_matches.map((m: any) => (
              <MatchCard key={m.id} match={m} />
            ))}
          </div>
        </section>
      </div>

      {/* Popular Players + Trending News */}
      <div className="grid lg:grid-cols-12 gap-6">
        <section className="lg:col-span-7 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-extrabold flex items-center gap-2">
              <Newspaper className="w-4 h-4 text-sky-500" /> Trending Cricket Editorial
            </h2>
            <Link href="/news" className="text-xs font-bold text-sky-500 hover:underline">
              All Stories →
            </Link>
          </div>
          <div className="grid sm:grid-cols-2 gap-3">
            {data.news.map((n: any) => {
              const title = n[`title_${language}`] || n.title_en;
              const summary = n[`summary_${language}`] || n.summary_en;
              return (
                <Link
                  key={n.id}
                  href="/news"
                  className="pulse-card pulse-card-hover p-4 space-y-2 block"
                >
                  <span className="text-[10px] font-extrabold uppercase text-emerald-500">
                    {n.category}
                  </span>
                  <h3 className="font-bold text-sm leading-snug">{title}</h3>
                  <p className="text-xs text-slate-500 dark:text-slate-400 line-clamp-3">
                    {summary}
                  </p>
                  <div className="text-[10px] text-slate-400">{n.source_attribution}</div>
                </Link>
              );
            })}
          </div>
        </section>

        <section className="lg:col-span-5 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-extrabold flex items-center gap-2">
              <Users className="w-4 h-4 text-emerald-500" /> Popular Players
            </h2>
            <Link href="/players" className="text-xs font-bold text-sky-500 hover:underline">
              Player Directory →
            </Link>
          </div>
          <div className="space-y-2.5">
            {data.popular_players.slice(0, 5).map((p: any) => (
              <Link
                key={p.id}
                href={`/players/${p.id}`}
                className="pulse-card pulse-card-hover p-3 flex items-center justify-between gap-3"
              >
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-sky-500/20 to-emerald-500/20 border border-sky-500/30 flex items-center justify-center font-black text-xs text-sky-400">
                    #{p.jersey_number || "XI"}
                  </div>
                  <div>
                    <div className="font-bold text-sm">{p.full_name}</div>
                    <div className="text-xs text-slate-500 dark:text-slate-400">
                      {p.country} · {p.playing_role}
                    </div>
                  </div>
                </div>
                <span className="text-xs font-bold text-sky-500">Stats →</span>
              </Link>
            ))}
          </div>
        </section>
      </div>
    </div>
  );
}
