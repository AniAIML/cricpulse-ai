"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Bot, Calculator, Info, Radio, ShieldAlert } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useApp } from "@/context/AppContext";

type TabId = "overview" | "scorecard" | "commentary" | "analytics" | "xi" | "info";

export default function LiveMatchDetailPage() {
  const params = useParams<{ id: string }>();
  const matchId = params.id;
  const { language } = useApp();

  const [tab, setTab] = useState<TabId>("overview");
  const [match, setMatch] = useState<any | null>(null);
  const [scorecard, setScorecard] = useState<any | null>(null);
  const [commentary, setCommentary] = useState<any[]>([]);
  const [commFilter, setCommFilter] = useState<string>("all");
  const [analytics, setAnalytics] = useState<any | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Interactive DLS Rain Calculator inside Analytics Tab
  const [dlsInput, setDlsInput] = useState({ t1Score: 192, t2Overs: 15, t2Wkts: 2 });
  const [dlsResult, setDlsResult] = useState<any | null>(null);

  useEffect(() => {
    if (!matchId) return;
    Promise.all([
      apiFetch(`/api/v1/matches/${matchId}`),
      apiFetch(`/api/v1/matches/${matchId}/scorecard`),
      apiFetch(`/api/v1/matches/${matchId}/analytics`),
    ])
      .then(([m, sc, an]) => {
        setMatch(m);
        setScorecard(sc);
        setAnalytics(an);
        setError(null);
      })
      .catch((err) => setError(err.message));
  }, [matchId]);

  useEffect(() => {
    if (!matchId) return;
    apiFetch(`/api/v1/matches/${matchId}/commentary?lang=${language}&filter_type=${commFilter}`)
      .then((res) => setCommentary(res.deliveries || []))
      .catch(() => setCommentary([]));
  }, [matchId, language, commFilter]);

  // Connect live WebSocket snapshot channel when available
  useEffect(() => {
    if (!matchId || typeof window === "undefined") return;
    const wsBase =
      process.env.NEXT_PUBLIC_WS_URL ||
      `${window.location.protocol === "https:" ? "wss:" : "ws:"}//${window.location.host}`;
    let ws: WebSocket | null = null;
    try {
      ws = new WebSocket(`${wsBase}/ws/matches/${matchId}`);
      ws.onmessage = (ev) => {
        try {
          const msg = JSON.parse(ev.data);
          if (msg.type === "MATCH_SNAPSHOT") {
            if (msg.overview) setMatch(msg.overview);
            if (msg.analytics) setAnalytics(msg.analytics);
          }
        } catch {
          // ignore
        }
      };
    } catch {
      // fallback to REST
    }
    return () => {
      ws?.close();
    };
  }, [matchId]);

  const runDlsCalculation = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const res = await apiFetch("/api/v1/analytics/dls", {
        method: "POST",
        body: JSON.stringify({
          team1_score: dlsInput.t1Score,
          team1_resources_used_pct: 100,
          team2_overs_available: dlsInput.t2Overs,
          team2_wickets_lost: dlsInput.t2Wkts,
          max_overs: match?.max_overs || 20,
        }),
      });
      setDlsResult(res);
    } catch {
      // ignore
    }
  };

  if (error) {
    return (
      <div className="pulse-card p-8 text-center space-y-2">
        <ShieldAlert className="w-8 h-8 text-rose-500 mx-auto" />
        <h2 className="text-lg font-bold">Match Not Found</h2>
        <p className="text-xs text-slate-500">{error}</p>
      </div>
    );
  }

  if (!match) {
    return <div className="h-72 rounded-2xl bg-slate-200 dark:bg-slate-800 animate-pulse" />;
  }

  const wp = analytics?.win_probability;

  return (
    <div className="space-y-5">
      {/* Match Header Scoreboard */}
      <section className="stadium-hero rounded-3xl p-6 sm:p-8 text-white space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
          <div className="flex items-center gap-2">
            <Link
              href={`/tournaments/${match.tournament?.id}`}
              className="font-bold text-cyan-300 hover:underline"
            >
              {match.tournament?.name}
            </Link>
            <span className="text-slate-400">· {match.match_number}</span>
            <span className="text-slate-400">· {match.venue}, {match.city}</span>
          </div>
          <div className="flex items-center gap-2">
            {match.is_demo && (
              <span className="px-2.5 py-0.5 rounded-full bg-amber-500/15 text-amber-400 border border-amber-500/40 font-extrabold">
                DEMO MATCH
              </span>
            )}
            {match.status === "LIVE" && (
              <span className="live-pill px-3 py-0.5 rounded-full font-black flex items-center gap-1.5">
                <Radio className="w-3 h-3 animate-pulse" /> LIVE
              </span>
            )}
            <Link
              href={`/assistant?match=${match.id}`}
              className="btn-turf px-3.5 py-1.5 rounded-xl flex items-center gap-1.5"
            >
              <Bot className="w-3.5 h-3.5" /> Ask Bedrock AI
            </Link>
          </div>
        </div>

        {/* Scores */}
        <div className="grid sm:grid-cols-2 gap-4 pt-1">
          {[match.home_team, match.away_team].map((tm: any) => (
            <div
              key={tm.code}
              className="p-4 sm:p-5 rounded-2xl bg-white/[0.05] border border-white/10 flex items-center justify-between"
            >
              <div className="flex items-center gap-3.5">
                <span
                  className="w-12 h-12 rounded-2xl text-white font-display font-black text-sm flex items-center justify-center shadow-lg border border-white/20"
                  style={{ background: `linear-gradient(135deg, ${tm.primary_color || "#00D9F5"}, #0284C7)` }}
                >
                  {tm.code}
                </span>
                <div>
                  <div className="font-extrabold text-base sm:text-lg">{tm.name}</div>
                  <div className="text-xs text-cyan-300/80 font-mono">
                    {tm.overs !== "-" ? `${tm.overs} overs` : "Awaiting innings"}
                  </div>
                </div>
              </div>
              <div className="text-2xl sm:text-3xl font-black font-mono">{tm.score}</div>
            </div>
          ))}
        </div>

        {/* Status + CRR / RRR / Target Bar */}
        <div className="flex flex-wrap items-center justify-between gap-3 pt-1 text-xs">
          <span className="font-extrabold text-sm text-[#00F5A0]">
            {match.status_text}
          </span>
          <div className="flex flex-wrap items-center gap-4 font-mono text-slate-300">
            <span>CRR: <strong className="text-white">{match.crr}</strong></span>
            {match.rrr !== null && <span>RRR: <strong className="text-white">{match.rrr}</strong></span>}
            {match.target_runs && <span>Target: <strong className="text-white">{match.target_runs}</strong></span>}
          </div>
        </div>
      </section>

      {/* 6 Navigation Tabs */}
      <div className="flex overflow-x-auto gap-2 pb-1">
        {(
          [
            ["overview", "Overview"],
            ["scorecard", "Scorecard"],
            ["commentary", "Commentary"],
            ["analytics", "Analytics & Win Prob"],
            ["xi", "Playing XI"],
            ["info", "Match Info"],
          ] as const
        ).map(([id, label]) => (
          <button
            key={id}
            type="button"
            onClick={() => setTab(id)}
            className={`px-4 py-2 rounded-xl text-xs font-extrabold whitespace-nowrap border transition ${
              tab === id
                ? "bg-sky-500 text-white border-sky-400 shadow"
                : "pulse-card hover:border-sky-500/40"
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {/* TAB 1: OVERVIEW */}
      {tab === "overview" && (
        <div className="grid lg:grid-cols-12 gap-5">
          <div className="lg:col-span-7 space-y-4">
            {/* Active Crease Batters & Current Bowler */}
            <div className="pulse-card p-5 space-y-4">
              <h3 className="text-sm font-extrabold uppercase tracking-wider text-sky-500">
                Live at the Crease
              </h3>
              {match.batters_at_crease?.length > 0 ? (
                <div className="overflow-x-auto">
                  <table className="w-full text-xs">
                    <thead>
                      <tr className="text-left text-slate-400 border-b border-slate-200 dark:border-slate-800">
                        <th className="pb-2">Batter</th>
                        <th className="pb-2 text-right">R</th>
                        <th className="pb-2 text-right">B</th>
                        <th className="pb-2 text-right">4s</th>
                        <th className="pb-2 text-right">6s</th>
                        <th className="pb-2 text-right">SR</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-200/50 dark:divide-slate-800/60">
                      {match.batters_at_crease.map((b: any) => (
                        <tr key={b.name}>
                          <td className="py-2.5 font-bold">
                            {b.name} {b.on_strike && <span className="text-emerald-500">*</span>}
                          </td>
                          <td className="py-2.5 text-right font-mono font-bold">{b.runs}</td>
                          <td className="py-2.5 text-right font-mono">{b.balls}</td>
                          <td className="py-2.5 text-right font-mono">{b.fours}</td>
                          <td className="py-2.5 text-right font-mono">{b.sixes}</td>
                          <td className="py-2.5 text-right font-mono">{b.strike_rate}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : (
                <p className="text-xs text-slate-400">Innings break or match not currently active at crease.</p>
              )}

              {match.current_bowler && (
                <div className="pt-3 border-t border-slate-200 dark:border-slate-800 flex items-center justify-between text-xs">
                  <div>
                    <span className="text-slate-400 mr-2">Current Bowler:</span>
                    <span className="font-bold">{match.current_bowler.name}</span>
                  </div>
                  <span className="font-mono font-semibold">
                    {match.current_bowler.overs}-{match.current_bowler.maidens}-{match.current_bowler.runs_conceded}-{match.current_bowler.wickets} (Econ {match.current_bowler.economy})
                  </span>
                </div>
              )}
            </div>

            {/* Editorial Summary & Key Moments */}
            <div className="pulse-card p-5 space-y-3">
              <h3 className="text-sm font-extrabold uppercase tracking-wider text-emerald-500">
                Match Summary ({language.toUpperCase()})
              </h3>
              <p className="text-xs sm:text-sm leading-relaxed">
                {match.editorial_summary?.[language] || match.editorial_summary?.en || match.pitch_report}
              </p>
              {match.editorial_summary?.key_moments?.length > 0 && (
                <ul className="space-y-1.5 pt-2 text-xs text-slate-600 dark:text-slate-300 list-disc pl-4">
                  {match.editorial_summary.key_moments.map((km: string) => (
                    <li key={km}>{km}</li>
                  ))}
                </ul>
              )}
            </div>
          </div>

          {/* Win Probability Snapshot */}
          <div className="lg:col-span-5 space-y-4">
            {wp && (
              <div className="pulse-card p-5 space-y-4">
                <div className="flex items-center justify-between">
                  <h3 className="text-sm font-extrabold uppercase tracking-wider text-sky-500">
                    Win Probability Estimate
                  </h3>
                  <span className="text-[10px] font-mono text-slate-400">{wp.model_version}</span>
                </div>

                <div className="space-y-2">
                  <div className="flex justify-between text-xs font-extrabold">
                    <span>{match.home_team.name}: {wp.home_win_prob}%</span>
                    <span>{match.away_team.name}: {wp.away_win_prob}%</span>
                  </div>
                  <div className="w-full h-3.5 rounded-full overflow-hidden bg-slate-800 flex">
                    <div
                      style={{ width: `${wp.home_win_prob}%`, backgroundColor: match.home_team.primary_color }}
                    />
                    <div
                      style={{ width: `${wp.away_win_prob}%`, backgroundColor: match.away_team.primary_color }}
                    />
                  </div>
                  <div className="text-[11px] text-slate-400">
                    Momentum: <strong className="text-slate-200">{wp.momentum_label}</strong> (±{wp.uncertainty_margin}% uncertainty)
                  </div>
                </div>

                <div className="space-y-2 pt-2 border-t border-slate-200 dark:border-slate-800">
                  {wp.factors?.map((f: any) => (
                    <div key={f.factor} className="text-xs">
                      <span className="font-bold">{f.factor}:</span>{" "}
                      <span className="text-slate-500 dark:text-slate-400">{f.detail}</span>
                    </div>
                  ))}
                </div>
                <p className="text-[10px] text-slate-400 italic">{wp.disclaimer}</p>
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 2: SCORECARD */}
      {tab === "scorecard" && (
        <div className="space-y-5">
          {scorecard?.innings?.map((inn: any) => (
            <div key={inn.innings_number} className="pulse-card p-5 space-y-4">
              <div className="flex items-center justify-between border-b border-slate-200 dark:border-slate-800 pb-3">
                <h3 className="font-extrabold text-base">
                  Innings {inn.innings_number}: {inn.team_name}
                </h3>
                <span className="font-mono font-black text-lg text-sky-500">
                  {inn.runs}/{inn.wickets} ({inn.overs} ov · RR {inn.run_rate})
                </span>
              </div>

              {/* Batting Table */}
              <div className="overflow-x-auto">
                <table className="w-full text-xs">
                  <thead>
                    <tr className="text-left text-slate-400 border-b border-slate-200 dark:border-slate-800">
                      <th className="pb-2">Batter</th>
                      <th className="pb-2">Dismissal</th>
                      <th className="pb-2 text-right">R</th>
                      <th className="pb-2 text-right">B</th>
                      <th className="pb-2 text-right">4s</th>
                      <th className="pb-2 text-right">6s</th>
                      <th className="pb-2 text-right">SR</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-200/50 dark:divide-slate-800/60">
                    {inn.batting.map((b: any) => (
                      <tr key={b.name}>
                        <td className="py-2 font-bold">
                          {b.player_id ? (
                            <Link href={`/players/${b.player_id}`} className="hover:text-sky-400">
                              {b.name}
                            </Link>
                          ) : (
                            b.name
                          )}
                        </td>
                        <td className="py-2 text-slate-500 dark:text-slate-400">{b.dismissal}</td>
                        <td className="py-2 text-right font-mono font-bold">{b.runs}</td>
                        <td className="py-2 text-right font-mono">{b.balls}</td>
                        <td className="py-2 text-right font-mono">{b.fours}</td>
                        <td className="py-2 text-right font-mono">{b.sixes}</td>
                        <td className="py-2 text-right font-mono">{b.strike_rate}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <div className="text-xs text-slate-500 dark:text-slate-400 font-mono">
                Extras: <strong>{inn.extras.total}</strong> (wd {inn.extras.wides}, nb {inn.extras.no_balls}, b {inn.extras.byes}, lb {inn.extras.leg_byes})
              </div>

              {/* Bowling Table */}
              <div className="overflow-x-auto pt-2">
                <table className="w-full text-xs">
                  <thead>
                    <tr className="text-left text-slate-400 border-b border-slate-200 dark:border-slate-800">
                      <th className="pb-2">Bowler</th>
                      <th className="pb-2 text-right">O</th>
                      <th className="pb-2 text-right">M</th>
                      <th className="pb-2 text-right">R</th>
                      <th className="pb-2 text-right">W</th>
                      <th className="pb-2 text-right">WD</th>
                      <th className="pb-2 text-right">NB</th>
                      <th className="pb-2 text-right">ECON</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-200/50 dark:divide-slate-800/60">
                    {inn.bowling.map((bw: any) => (
                      <tr key={bw.name}>
                        <td className="py-2 font-bold">{bw.name}</td>
                        <td className="py-2 text-right font-mono">{bw.overs}</td>
                        <td className="py-2 text-right font-mono">{bw.maidens}</td>
                        <td className="py-2 text-right font-mono">{bw.runs_conceded}</td>
                        <td className="py-2 text-right font-mono font-bold text-emerald-500">{bw.wickets}</td>
                        <td className="py-2 text-right font-mono">{bw.wides}</td>
                        <td className="py-2 text-right font-mono">{bw.no_balls}</td>
                        <td className="py-2 text-right font-mono">{bw.economy}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              {/* Fall of Wickets & Partnerships */}
              {inn.fall_of_wickets?.length > 0 && (
                <div className="text-xs space-y-1 pt-2 border-t border-slate-200 dark:border-slate-800">
                  <div className="font-bold text-slate-400">Fall of Wickets:</div>
                  <div className="flex flex-wrap gap-2">
                    {inn.fall_of_wickets.map((f: any) => (
                      <span key={f.wicket} className="px-2 py-1 rounded bg-slate-100 dark:bg-slate-900">
                        {f.score} ({f.player}, {f.over} ov)
                      </span>
                    ))}
                  </div>
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {/* TAB 3: BALL-BY-BALL COMMENTARY */}
      {tab === "commentary" && (
        <div className="pulse-card p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="text-sm font-extrabold">
              Ball-by-Ball Commentary ({language.toUpperCase()})
            </h3>
            <div className="flex gap-2">
              {[
                ["all", "All Balls"],
                ["boundaries", "4s & 6s"],
                ["wickets", "Wickets"],
                ["extras", "Extras"],
              ].map(([fid, flabel]) => (
                <button
                  key={fid}
                  type="button"
                  onClick={() => setCommFilter(fid)}
                  className={`px-3 py-1 rounded-lg text-xs font-bold ${
                    commFilter === fid
                      ? "bg-sky-500 text-white"
                      : "bg-slate-100 dark:bg-slate-900"
                  }`}
                >
                  {flabel}
                </button>
              ))}
            </div>
          </div>

          {commentary.length === 0 ? (
            <p className="text-xs text-slate-400 py-6 text-center">
              No commentary events match this filter yet.
            </p>
          ) : (
            <div className="space-y-3">
              {commentary.map((b) => (
                <div
                  key={b.id}
                  className="p-3.5 rounded-xl bg-slate-100/70 dark:bg-slate-900/70 border border-slate-200/70 dark:border-slate-800 flex items-start gap-3"
                >
                  <div className="flex flex-col items-center shrink-0 w-12">
                    <span className="font-mono text-xs font-bold text-slate-400">{b.overs_label}</span>
                    <span
                      className={`mt-1 w-8 h-8 rounded-full font-black text-xs flex items-center justify-center text-white ${
                        b.is_wicket
                          ? "bg-rose-600"
                          : b.is_six
                            ? "bg-purple-600"
                            : b.is_four
                              ? "bg-emerald-600"
                              : b.extra_type
                                ? "bg-amber-600"
                                : "bg-slate-700"
                      }`}
                    >
                      {b.is_wicket ? "W" : b.extra_type ? b.extra_type : b.runs_total}
                    </span>
                  </div>
                  <div className="flex-1 space-y-1">
                    <div className="text-xs font-bold text-sky-500">
                      {b.bowler} to {b.batter}
                    </div>
                    <p className="text-xs sm:text-sm leading-relaxed">{b.text}</p>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* TAB 4: ANALYTICS & DLS */}
      {tab === "analytics" && analytics && (
        <div className="space-y-6">
          <div className="grid md:grid-cols-3 gap-4">
            <div className="pulse-card p-4">
              <div className="text-xs text-slate-400">Projected Score Range</div>
              <div className="text-2xl font-black font-mono text-sky-400 mt-1">
                {analytics.projected_score.low} – {analytics.projected_score.high}
              </div>
              <div className="text-xs text-slate-400">Midpoint Estimate: {analytics.projected_score.mid}</div>
            </div>
            <div className="pulse-card p-4">
              <div className="text-xs text-slate-400">Venue 1st Innings Avg</div>
              <div className="text-2xl font-black font-mono text-emerald-400 mt-1">
                {analytics.venue_stats?.avg_1st_innings || 180}
              </div>
              <div className="text-xs text-slate-400">
                Chasing Win %: {analytics.venue_stats?.chasing_win_pct || 50}%
              </div>
            </div>
            <div className="pulse-card p-4">
              <div className="text-xs text-slate-400">Head-to-Head Record</div>
              <div className="text-2xl font-black font-mono mt-1">
                {analytics.h2h_summary?.home_wins || 0} – {analytics.h2h_summary?.away_wins || 0}
              </div>
              <div className="text-xs text-slate-400">
                Total Played: {analytics.h2h_summary?.total_played || 0}
              </div>
            </div>
          </div>

          {analytics.over_comparison?.length > 0 && (
            <div className="grid lg:grid-cols-2 gap-5">
              <div className="pulse-card p-5 space-y-3">
                <h3 className="text-sm font-extrabold">Cumulative Scoring Worm</h3>
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={analytics.over_comparison}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                      <XAxis dataKey="over" stroke="#94a3b8" fontSize={11} />
                      <YAxis stroke="#94a3b8" fontSize={11} />
                      <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "#0ea5e9", fontSize: 12 }} />
                      <Legend />
                      <Area
                        type="monotone"
                        dataKey={`${match.home_team.code}_total`}
                        name={`${match.home_team.code} Total`}
                        stroke="#0ea5e9"
                        fill="#0ea5e9"
                        fillOpacity={0.2}
                      />
                      <Area
                        type="monotone"
                        dataKey={`${match.away_team.code}_total`}
                        name={`${match.away_team.code} Total`}
                        stroke="#10b981"
                        fill="#10b981"
                        fillOpacity={0.2}
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div className="pulse-card p-5 space-y-3">
                <h3 className="text-sm font-extrabold">Over-by-Over Manhattan Runs</h3>
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={analytics.over_comparison}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                      <XAxis dataKey="over" stroke="#94a3b8" fontSize={11} />
                      <YAxis stroke="#94a3b8" fontSize={11} />
                      <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "#10b981", fontSize: 12 }} />
                      <Legend />
                      <Bar dataKey={`${match.home_team.code}_runs`} name={`${match.home_team.code} Runs/Over`} fill="#0ea5e9" />
                      <Bar dataKey={`${match.away_team.code}_runs`} name={`${match.away_team.code} Runs/Over`} fill="#f59e0b" />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>
          )}

          {/* Interactive DLS Rain Target Calculator */}
          <form onSubmit={runDlsCalculation} className="pulse-card p-5 space-y-4">
            <div className="flex items-center gap-2 text-sm font-extrabold text-sky-400">
              <Calculator className="w-4 h-4" /> Duckworth-Lewis-Stern (DLS) Rain Par Simulator
            </div>
            <div className="grid sm:grid-cols-4 gap-3 text-xs">
              <label className="space-y-1">
                <span className="text-slate-400">Team 1 Total</span>
                <input
                  type="number"
                  value={dlsInput.t1Score}
                  onChange={(e) => setDlsInput({ ...dlsInput, t1Score: Number(e.target.value) })}
                  className="w-full px-3 py-2 rounded-lg bg-slate-100 dark:bg-slate-900 border border-slate-700"
                />
              </label>
              <label className="space-y-1">
                <span className="text-slate-400">Team 2 Overs Available</span>
                <input
                  type="number"
                  step="0.1"
                  value={dlsInput.t2Overs}
                  onChange={(e) => setDlsInput({ ...dlsInput, t2Overs: Number(e.target.value) })}
                  className="w-full px-3 py-2 rounded-lg bg-slate-100 dark:bg-slate-900 border border-slate-700"
                />
              </label>
              <label className="space-y-1">
                <span className="text-slate-400">Team 2 Wickets Lost</span>
                <input
                  type="number"
                  min={0}
                  max={9}
                  value={dlsInput.t2Wkts}
                  onChange={(e) => setDlsInput({ ...dlsInput, t2Wkts: Number(e.target.value) })}
                  className="w-full px-3 py-2 rounded-lg bg-slate-100 dark:bg-slate-900 border border-slate-700"
                />
              </label>
              <div className="flex items-end">
                <button type="submit" className="w-full btn-electric py-2 rounded-lg text-xs">
                  Compute DLS Target
                </button>
              </div>
            </div>
            {dlsResult && (
              <div className="p-3 rounded-xl bg-emerald-500/10 border border-emerald-500/35 text-xs font-semibold text-emerald-400">
                {dlsResult.explanation}
              </div>
            )}
          </form>
        </div>
      )}

      {/* TAB 5: PLAYING XI */}
      {tab === "xi" && (
        <div className="grid md:grid-cols-2 gap-5">
          {Object.entries(match.playing_xi || {}).map(([teamCode, players]: [string, any]) => (
            <div key={teamCode} className="pulse-card p-5 space-y-3">
              <h3 className="text-sm font-extrabold text-sky-400">{teamCode} Playing XI</h3>
              {Array.isArray(players) && players.length > 0 ? (
                <ol className="space-y-2 text-xs list-decimal pl-5">
                  {players.map((pName: string) => (
                    <li key={pName} className="font-semibold">
                      {pName}
                    </li>
                  ))}
                </ol>
              ) : (
                <p className="text-xs text-slate-400">Playing XI will be confirmed at the Toss.</p>
              )}
            </div>
          ))}
        </div>
      )}

      {/* TAB 6: MATCH INFO */}
      {tab === "info" && (
        <div className="pulse-card p-5 space-y-3 text-xs">
          <h3 className="text-sm font-extrabold flex items-center gap-2 text-sky-400">
            <Info className="w-4 h-4" /> Match Details & Conditions
          </h3>
          <div className="grid sm:grid-cols-2 gap-3">
            <div><span className="text-slate-400">Format:</span> <strong>{match.format}</strong></div>
            <div><span className="text-slate-400">Venue:</span> <strong>{match.venue}, {match.city}</strong></div>
            <div><span className="text-slate-400">Toss:</span> <strong>{match.toss_text || "Pending"}</strong></div>
            <div><span className="text-slate-400">Weather:</span> <strong>{match.weather_summary}</strong></div>
            <div><span className="text-slate-400">Umpires:</span> <strong>{match.umpires || "TBA"}</strong></div>
            <div><span className="text-slate-400">Match Referee:</span> <strong>{match.referee || "TBA"}</strong></div>
          </div>
          <div className="pt-2 border-t border-slate-200 dark:border-slate-800">
            <span className="text-slate-400 block mb-1">Pitch Report:</span>
            <p className="leading-relaxed">{match.pitch_report}</p>
          </div>
        </div>
      )}
    </div>
  );
}
