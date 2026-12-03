"use client";

import React, { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Scale } from "lucide-react";
import { apiFetch } from "@/lib/api";

export default function PlayerComparePage() {
  const [players, setPlayers] = useState<any[]>([]);
  const [playerA, setPlayerA] = useState("pl-kohli");
  const [playerB, setPlayerB] = useState("pl-rohit");
  const [format, setFormat] = useState("ODI");
  const [comparison, setComparison] = useState<any | null>(null);

  useEffect(() => {
    apiFetch("/api/v1/players").then((d) => setPlayers(d.players || []));
  }, []);

  useEffect(() => {
    if (!playerA || !playerB) return;
    apiFetch("/api/v1/players/compare", {
      method: "POST",
      body: JSON.stringify({ player_a_id: playerA, player_b_id: playerB, format }),
    })
      .then(setComparison)
      .catch(() => setComparison(null));
  }, [playerA, playerB, format]);

  const chartData = comparison
    ? [
        {
          metric: "Batting Avg",
          [comparison.player_a.short_name]: comparison.format_stat_a?.batting_average || 0,
          [comparison.player_b.short_name]: comparison.format_stat_b?.batting_average || 0,
        },
        {
          metric: "Strike Rate",
          [comparison.player_a.short_name]: comparison.format_stat_a?.strike_rate || 0,
          [comparison.player_b.short_name]: comparison.format_stat_b?.strike_rate || 0,
        },
        {
          metric: "50s + 100s",
          [comparison.player_a.short_name]:
            (comparison.format_stat_a?.hundreds || 0) + (comparison.format_stat_a?.fifties || 0),
          [comparison.player_b.short_name]:
            (comparison.format_stat_b?.hundreds || 0) + (comparison.format_stat_b?.fifties || 0),
        },
      ]
    : [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-black flex items-center gap-2">
          <Scale className="w-6 h-6 text-sky-400" /> Head-to-Head Player Comparison Engine
        </h1>
        <p className="text-xs text-slate-500 dark:text-slate-400">
          Benchmark batting average, strike rate, boundary output, and bowling impact across formats
        </p>
      </div>

      <div className="pulse-card p-5 grid sm:grid-cols-3 gap-4 text-xs">
        <label className="space-y-1">
          <span className="font-bold text-slate-400">Player A</span>
          <select
            value={playerA}
            onChange={(e) => setPlayerA(e.target.value)}
            className="w-full px-3 py-2 rounded-lg bg-slate-100 dark:bg-slate-900 border border-slate-700 font-semibold"
          >
            {players.map((p) => (
              <option key={p.id} value={p.id}>
                {p.full_name} ({p.country})
              </option>
            ))}
          </select>
        </label>

        <label className="space-y-1">
          <span className="font-bold text-slate-400">Player B</span>
          <select
            value={playerB}
            onChange={(e) => setPlayerB(e.target.value)}
            className="w-full px-3 py-2 rounded-lg bg-slate-100 dark:bg-slate-900 border border-slate-700 font-semibold"
          >
            {players.map((p) => (
              <option key={p.id} value={p.id}>
                {p.full_name} ({p.country})
              </option>
            ))}
          </select>
        </label>

        <label className="space-y-1">
          <span className="font-bold text-slate-400">Format</span>
          <select
            value={format}
            onChange={(e) => setFormat(e.target.value)}
            className="w-full px-3 py-2 rounded-lg bg-slate-100 dark:bg-slate-900 border border-slate-700 font-semibold"
          >
            {["ODI", "T20I", "TEST", "IPL"].map((f) => (
              <option key={f} value={f}>
                {f}
              </option>
            ))}
          </select>
        </label>
      </div>

      {comparison && (
        <div className="grid lg:grid-cols-12 gap-5">
          <div className="lg:col-span-7 pulse-card p-5 space-y-4">
            <h2 className="text-sm font-extrabold">Statistical Side-by-Side ({comparison.format})</h2>
            <table className="w-full text-xs">
              <thead>
                <tr className="border-b border-slate-200 dark:border-slate-800 text-slate-400">
                  <th className="py-2 text-left">Metric</th>
                  <th className="py-2 text-right text-sky-400">{comparison.player_a.full_name}</th>
                  <th className="py-2 text-right text-emerald-400">{comparison.player_b.full_name}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200/50 dark:divide-slate-800/60 font-mono">
                {[
                  ["Matches", "matches"],
                  ["Runs", "runs"],
                  ["Highest Score", "highest_score"],
                  ["Batting Average", "batting_average"],
                  ["Strike Rate", "strike_rate"],
                  ["Hundreds", "hundreds"],
                  ["Fifties", "fifties"],
                  ["Sixes", "sixes"],
                  ["Wickets", "wickets"],
                ].map(([label, key]) => (
                  <tr key={key}>
                    <td className="py-2 font-sans text-slate-400">{label}</td>
                    <td className="py-2 text-right font-bold">{comparison.format_stat_a?.[key] ?? "-"}</td>
                    <td className="py-2 text-right font-bold">{comparison.format_stat_b?.[key] ?? "-"}</td>
                  </tr>
                ))}
              </tbody>
            </table>

            <div className="p-3.5 rounded-xl bg-sky-500/10 border border-sky-500/30 space-y-1 text-xs">
              {comparison.verdict_points?.map((pt: string) => (
                <div key={pt}>• {pt}</div>
              ))}
            </div>
          </div>

          <div className="lg:col-span-5 pulse-card p-5 space-y-3">
            <h2 className="text-sm font-extrabold">Visual Benchmark</h2>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="metric" stroke="#94a3b8" fontSize={11} />
                  <YAxis stroke="#94a3b8" fontSize={11} />
                  <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "#0ea5e9", fontSize: 12 }} />
                  <Legend />
                  <Bar dataKey={comparison.player_a.short_name} fill="#0ea5e9" />
                  <Bar dataKey={comparison.player_b.short_name} fill="#10b981" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
