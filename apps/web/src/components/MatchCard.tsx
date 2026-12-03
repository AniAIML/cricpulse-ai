"use client";

import React from "react";
import Link from "next/link";
import { MapPin, Radio, Star } from "lucide-react";
import { useApp } from "@/context/AppContext";

export default function MatchCard({ match }: { match: any }) {
  const { favoriteTeams, toggleFavoriteTeam } = useApp();
  const isLive = match.status === "LIVE";
  const isFav =
    favoriteTeams.includes(match.home_team?.id) || favoriteTeams.includes(match.away_team?.id);

  return (
    <div className="pulse-card pulse-card-hover p-4 flex flex-col justify-between gap-3 relative overflow-hidden">
      {/* Top Tournament + Live / Demo Badges */}
      <div className="flex items-center justify-between gap-2 text-xs">
        <span className="font-semibold text-sky-500 dark:text-sky-400 truncate">
          {match.tournament?.short_name || match.format} · {match.match_number}
        </span>
        <div className="flex items-center gap-1.5 shrink-0">
          {match.is_demo && (
            <span className="px-2 py-0.5 rounded-full text-[10px] font-extrabold bg-amber-500/15 text-amber-500 border border-amber-500/35">
              DEMO
            </span>
          )}
          {isLive ? (
            <span className="px-2 py-0.5 rounded-full text-[10px] font-extrabold bg-emerald-500/15 text-emerald-500 border border-emerald-500/40 flex items-center gap-1">
              <Radio className="w-3 h-3 animate-pulse" /> LIVE
            </span>
          ) : (
            <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-slate-500/15 text-slate-500 dark:text-slate-400">
              {match.status}
            </span>
          )}
          <button
            type="button"
            onClick={() => void toggleFavoriteTeam(match.home_team?.id)}
            title="Toggle Favorite Team"
            className={`p-1 rounded hover:bg-slate-500/10 ${isFav ? "text-amber-400" : "text-slate-400"}`}
          >
            <Star className="w-3.5 h-3.5 fill-current" />
          </button>
        </div>
      </div>

      {/* Team Score Rows */}
      <Link href={`/matches/${match.id}`} className="space-y-2.5 block">
        {[match.home_team, match.away_team].map((tm: any) => (
          <div key={tm.code} className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-2.5 min-w-0">
              <span
                className="w-8 h-8 rounded-lg text-white font-extrabold text-xs flex items-center justify-center shrink-0 shadow-sm"
                style={{ backgroundColor: tm.primary_color || "#0EA5E9" }}
              >
                {tm.code}
              </span>
              <span className="font-bold text-sm truncate">{tm.name}</span>
            </div>
            <div className="text-right font-mono">
              <span className="font-extrabold text-sm">{tm.score}</span>
              {tm.overs && tm.overs !== "-" && (
                <span className="text-xs text-slate-500 dark:text-slate-400 ml-1.5">
                  ({tm.overs} ov)
                </span>
              )}
            </div>
          </div>
        ))}
      </Link>

      {/* Status & Venue Footer */}
      <div className="pt-2 border-t border-slate-200/60 dark:border-slate-800/80 flex items-center justify-between gap-2 text-xs">
        <span className="font-semibold text-emerald-600 dark:text-emerald-400 truncate">
          {match.status_text}
        </span>
        <span className="text-[11px] text-slate-500 dark:text-slate-400 flex items-center gap-1 shrink-0">
          <MapPin className="w-3 h-3" /> {match.city}
        </span>
      </div>
    </div>
  );
}
