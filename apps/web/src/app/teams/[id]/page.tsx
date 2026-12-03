"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import MatchCard from "@/components/MatchCard";
import { apiFetch } from "@/lib/api";

export default function TeamDetailPage() {
  const { id } = useParams<{ id: string }>();
  const [team, setTeam] = useState<any | null>(null);

  useEffect(() => {
    if (!id) return;
    apiFetch(`/api/v1/teams/${id}`).then(setTeam).catch(() => setTeam(null));
  }, [id]);

  if (!team) {
    return <div className="h-64 rounded-2xl bg-slate-200 dark:bg-slate-800 animate-pulse" />;
  }

  return (
    <div className="space-y-6">
      <div className="pulse-card p-6 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-4">
          <div
            className="w-16 h-16 rounded-2xl text-white font-black text-xl flex items-center justify-center shadow-lg"
            style={{ backgroundColor: team.primary_color }}
          >
            {team.code}
          </div>
          <div>
            <span className="text-xs font-bold text-sky-400">{team.team_type}</span>
            <h1 className="text-2xl font-black">{team.name}</h1>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Captain: {team.captain_name} · Coach: {team.coach_name} · {team.home_ground}
            </p>
          </div>
        </div>

        <div className="flex gap-3 text-center text-xs font-mono">
          {team.icc_ranking_t20 && (
            <div className="p-2.5 rounded-xl bg-slate-100 dark:bg-slate-900">
              <div className="text-slate-400">T20 Rank</div>
              <div className="font-black text-base text-sky-400">#{team.icc_ranking_t20}</div>
            </div>
          )}
          {team.icc_ranking_odi && (
            <div className="p-2.5 rounded-xl bg-slate-100 dark:bg-slate-900">
              <div className="text-slate-400">ODI Rank</div>
              <div className="font-black text-base text-emerald-400">#{team.icc_ranking_odi}</div>
            </div>
          )}
          <div className="p-2.5 rounded-xl bg-slate-100 dark:bg-slate-900">
            <div className="text-slate-400">Titles</div>
            <div className="font-black text-base text-amber-400">{team.titles_won}</div>
          </div>
        </div>
      </div>

      {team.squad?.length > 0 && (
        <section className="space-y-3">
          <h2 className="text-base font-extrabold">Key Squad Members</h2>
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3">
            {team.squad.map((p: any) => (
              <Link
                key={p.id}
                href={`/players/${p.id}`}
                className="pulse-card pulse-card-hover p-4 block space-y-1"
              >
                <div className="font-bold text-sm">{p.full_name}</div>
                <div className="text-xs text-slate-400">{p.playing_role}</div>
              </Link>
            ))}
          </div>
        </section>
      )}

      {team.matches?.length > 0 && (
        <section className="space-y-3">
          <h2 className="text-base font-extrabold">Fixtures & Results</h2>
          <div className="grid md:grid-cols-2 gap-4">
            {team.matches.map((m: any) => (
              <MatchCard key={m.id} match={m} />
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
