"use client";

import React, { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import MatchCard from "@/components/MatchCard";
import { apiFetch } from "@/lib/api";

export default function TournamentDetailPage() {
  const { id } = useParams<{ id: string }>();
  const [trn, setTrn] = useState<any | null>(null);

  useEffect(() => {
    if (!id) return;
    apiFetch(`/api/v1/tournaments/${id}`).then(setTrn).catch(() => setTrn(null));
  }, [id]);

  if (!trn) {
    return <div className="h-64 rounded-2xl bg-slate-200 dark:bg-slate-800 animate-pulse" />;
  }

  return (
    <div className="space-y-6">
      <div className="pulse-card p-6 space-y-2">
        <div className="flex items-center gap-2 text-xs">
          <span className="px-2.5 py-0.5 rounded bg-sky-500/15 text-sky-400 font-bold">
            {trn.category} · {trn.format}
          </span>
          {trn.is_demo && (
            <span className="px-2 py-0.5 rounded bg-amber-500/15 text-amber-400 font-bold">
              DEMO STANDINGS
            </span>
          )}
        </div>
        <h1 className="text-2xl font-black">{trn.name}</h1>
        <p className="text-xs text-emerald-500 font-semibold">{trn.qualification_notes}</p>
      </div>

      {/* Points Table */}
      <div className="pulse-card p-5 space-y-3">
        <h2 className="text-sm font-extrabold uppercase tracking-wider text-sky-400">
          Points Table & Qualification Track
        </h2>
        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead>
              <tr className="text-left text-slate-400 border-b border-slate-200 dark:border-slate-800">
                <th className="pb-2">#</th>
                <th className="pb-2">Team</th>
                <th className="pb-2 text-right">P</th>
                <th className="pb-2 text-right">W</th>
                <th className="pb-2 text-right">L</th>
                <th className="pb-2 text-right">NR/D</th>
                <th className="pb-2 text-right">NRR / PCT</th>
                <th className="pb-2 text-right">Pts</th>
                <th className="pb-2 text-right">Scenario</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200/50 dark:divide-slate-800/60">
              {trn.standings?.map((row: any) => (
                <tr key={row.team_code}>
                  <td className="py-2.5 font-mono">{row.pos}</td>
                  <td className="py-2.5 font-extrabold">{row.team_name}</td>
                  <td className="py-2.5 text-right font-mono">{row.p}</td>
                  <td className="py-2.5 text-right font-mono text-emerald-500 font-bold">{row.w}</td>
                  <td className="py-2.5 text-right font-mono">{row.l}</td>
                  <td className="py-2.5 text-right font-mono">{row.nr}</td>
                  <td className="py-2.5 text-right font-mono">{row.nrr}</td>
                  <td className="py-2.5 text-right font-mono font-black text-sky-400">{row.pts}</td>
                  <td className="py-2.5 text-right text-slate-400">{row.qualified_hint}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Top Scorers & Top Wicket-Takers */}
      <div className="grid md:grid-cols-2 gap-5">
        <div className="pulse-card p-5 space-y-3">
          <h3 className="text-sm font-extrabold text-amber-400">Top Run Scorers</h3>
          {trn.top_run_scorers?.map((s: any) => (
            <div key={s.player_name} className="flex items-center justify-between text-xs py-1.5 border-b border-slate-800/40">
              <span className="font-bold">{s.player_name} ({s.team})</span>
              <span className="font-mono">{s.runs} runs · SR {s.sr}</span>
            </div>
          ))}
        </div>
        <div className="pulse-card p-5 space-y-3">
          <h3 className="text-sm font-extrabold text-emerald-400">Top Wicket Takers</h3>
          {trn.top_wicket_takers?.map((w: any) => (
            <div key={w.player_name} className="flex items-center justify-between text-xs py-1.5 border-b border-slate-800/40">
              <span className="font-bold">{w.player_name} ({w.team})</span>
              <span className="font-mono">{w.wickets} wkts · Econ {w.econ}</span>
            </div>
          ))}
        </div>
      </div>

      {trn.fixtures?.length > 0 && (
        <div className="space-y-3">
          <h3 className="text-base font-extrabold">Tournament Fixtures & Results</h3>
          <div className="grid md:grid-cols-2 gap-4">
            {trn.fixtures.map((m: any) => (
              <MatchCard key={m.id} match={m} />
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
