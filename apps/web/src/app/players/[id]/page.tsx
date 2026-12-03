"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { Award, Scale } from "lucide-react";
import { apiFetch } from "@/lib/api";

export default function PlayerProfilePage() {
  const { id } = useParams<{ id: string }>();
  const [player, setPlayer] = useState<any | null>(null);

  useEffect(() => {
    if (!id) return;
    apiFetch(`/api/v1/players/${id}`).then(setPlayer).catch(() => setPlayer(null));
  }, [id]);

  if (!player) {
    return <div className="h-64 rounded-2xl bg-slate-200 dark:bg-slate-800 animate-pulse" />;
  }

  return (
    <div className="space-y-6">
      <div className="pulse-card p-6 flex flex-wrap items-start justify-between gap-4">
        <div className="space-y-2 max-w-2xl">
          <div className="flex items-center gap-2 text-xs">
            <span className="px-2.5 py-0.5 rounded-full bg-sky-500/15 text-sky-400 font-bold">
              {player.country}
            </span>
            <span className="text-slate-400">{player.playing_role}</span>
          </div>
          <h1 className="text-3xl font-black">{player.full_name}</h1>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Batting: <strong>{player.batting_style}</strong> · Bowling: <strong>{player.bowling_style}</strong>
          </p>
          <p className="text-xs sm:text-sm leading-relaxed pt-1">{player.bio}</p>
        </div>

        <Link
          href={`/compare?a=${player.id}`}
          className="btn-electric px-4 py-2 rounded-xl text-xs flex items-center gap-1.5"
        >
          <Scale className="w-4 h-4" /> Compare Player
        </Link>
      </div>

      {/* Format-wise Career Matrix */}
      <div className="pulse-card p-5 space-y-3">
        <h2 className="text-sm font-extrabold uppercase tracking-wider text-sky-400">
          Format-Wise Career Statistics
        </h2>
        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead>
              <tr className="text-left text-slate-400 border-b border-slate-200 dark:border-slate-800">
                <th className="pb-2">Format</th>
                <th className="pb-2 text-right">Mat</th>
                <th className="pb-2 text-right">Inn</th>
                <th className="pb-2 text-right">Runs</th>
                <th className="pb-2 text-right">HS</th>
                <th className="pb-2 text-right">Bat Avg</th>
                <th className="pb-2 text-right">SR</th>
                <th className="pb-2 text-right">100s / 50s</th>
                <th className="pb-2 text-right">Wkts</th>
                <th className="pb-2 text-right">BBI</th>
                <th className="pb-2 text-right">Econ</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200/50 dark:divide-slate-800/60">
              {player.statistics?.map((s: any) => (
                <tr key={s.format}>
                  <td className="py-2.5 font-extrabold text-sky-400">{s.format}</td>
                  <td className="py-2.5 text-right font-mono">{s.matches}</td>
                  <td className="py-2.5 text-right font-mono">{s.innings}</td>
                  <td className="py-2.5 text-right font-mono font-bold">{s.runs}</td>
                  <td className="py-2.5 text-right font-mono">{s.highest_score}</td>
                  <td className="py-2.5 text-right font-mono">{s.batting_average}</td>
                  <td className="py-2.5 text-right font-mono">{s.strike_rate}</td>
                  <td className="py-2.5 text-right font-mono">{s.hundreds} / {s.fifties}</td>
                  <td className="py-2.5 text-right font-mono font-bold text-emerald-400">{s.wickets}</td>
                  <td className="py-2.5 text-right font-mono">{s.best_bowling}</td>
                  <td className="py-2.5 text-right font-mono">{s.economy}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Career Records & Recent Form */}
      <div className="grid md:grid-cols-2 gap-5">
        <div className="pulse-card p-5 space-y-3">
          <h3 className="text-sm font-extrabold flex items-center gap-2 text-amber-400">
            <Award className="w-4 h-4" /> Career Milestones & Records
          </h3>
          <ul className="space-y-2 text-xs list-disc pl-4">
            {player.career_records?.map((r: string) => (
              <li key={r}>{r}</li>
            ))}
          </ul>
        </div>
        <div className="pulse-card p-5 space-y-3">
          <h3 className="text-sm font-extrabold text-emerald-400">Last 5 Match Outputs</h3>
          <div className="flex gap-2">
            {player.recent_performances?.map((val: number, idx: number) => (
              <div
                key={idx}
                className="flex-1 p-3 rounded-xl bg-slate-100 dark:bg-slate-900 text-center font-mono font-extrabold text-base"
              >
                {val}
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
