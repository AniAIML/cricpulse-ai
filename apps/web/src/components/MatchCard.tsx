"use client";

import React, { useState } from "react";
import Link from "next/link";
import { ArrowUpRight, MapPin, Star } from "lucide-react";
import { useApp } from "@/context/AppContext";

function TeamCrest({ team }: { team: any }) {
  const [imgFailed, setImgFailed] = useState(false);
  if (team?.logo_url && !imgFailed) {
    return (
      <img
        src={team.logo_url}
        alt={team.code}
        onError={() => setImgFailed(true)}
        className="w-10 h-10 rounded-xl object-cover bg-slate-900 border border-white/15 shrink-0 shadow-md"
      />
    );
  }
  return (
    <div
      className="w-10 h-10 rounded-xl text-white font-black text-xs flex items-center justify-center shrink-0 shadow-md border border-white/20"
      style={{
        background: `linear-gradient(135deg, ${team?.primary_color || "#00D9F5"}, ${team?.secondary_color || "#0284C7"})`,
      }}
    >
      {team?.code?.slice(0, 4) || "XI"}
    </div>
  );
}

export default function MatchCard({ match }: { match: any }) {
  const { favoriteTeams, toggleFavoriteTeam } = useApp();
  const isLive = match.status === "LIVE";
  const isCompleted = match.status === "COMPLETED";
  const isFav =
    favoriteTeams.includes(match.home_team?.id) || favoriteTeams.includes(match.away_team?.id);

  const homeProb = typeof match.home_win_prob === "number" ? match.home_win_prob : 50;
  const awayProb = typeof match.away_win_prob === "number" ? match.away_win_prob : 50;

  return (
    <div className="pulse-card pulse-card-hover group relative overflow-hidden flex flex-col justify-between">
      {/* Top Broadcast Dual-Team Accent Line */}
      <div
        className="h-1 w-full"
        style={{
          background: `linear-gradient(90deg, ${match.home_team?.primary_color || "#00D9F5"} 0%, ${match.away_team?.primary_color || "#00F5A0"} 100%)`,
        }}
      />

      <div className="p-4 sm:p-5 flex-1 flex flex-col justify-between gap-4">
        {/* Header: Series + Format + Status Badge */}
        <div className="flex items-center justify-between gap-2">
          <div className="min-w-0">
            <span className="text-[11px] font-bold uppercase tracking-wider text-cyan-500 dark:text-cyan-400 block truncate">
              {match.tournament?.short_name || match.format}
            </span>
            <span className="text-[10px] text-slate-500 dark:text-slate-400">
              {match.format} · {match.match_number}
            </span>
          </div>

          <div className="flex items-center gap-1.5 shrink-0">
            {match.is_demo && (
              <span className="px-2 py-0.5 rounded-full text-[10px] font-extrabold bg-amber-500/15 text-amber-400 border border-amber-500/30">
                DEMO
              </span>
            )}
            {isLive ? (
              <span className="live-pill px-2.5 py-0.5 rounded-full text-[10px] font-black tracking-wider flex items-center gap-1.5">
                <span className="w-1.5 h-1.5 rounded-full bg-[#ff3366] animate-ping" />
                LIVE
              </span>
            ) : (
              <span
                className={`px-2.5 py-0.5 rounded-full text-[10px] font-extrabold tracking-wider ${
                  isCompleted
                    ? "bg-emerald-500/15 text-emerald-500 border border-emerald-500/30"
                    : "bg-sky-500/15 text-sky-400 border border-sky-500/30"
                }`}
              >
                {match.status}
              </span>
            )}
            <button
              type="button"
              onClick={() => void toggleFavoriteTeam(match.home_team?.id)}
              title="Pin Favorite Team"
              className={`p-1 rounded-lg hover:bg-white/10 transition ${
                isFav ? "text-amber-400" : "text-slate-400 opacity-60 hover:opacity-100"
              }`}
            >
              <Star className="w-3.5 h-3.5 fill-current" />
            </button>
          </div>
        </div>

        {/* Symmetrical Scoreboard Rows */}
        <Link href={`/matches/${match.id}`} className="space-y-3 block">
          {[match.home_team, match.away_team].map((tm: any, idx: number) => {
            const hasBatted = tm?.score && tm.score !== "Yet to bat";
            return (
              <div key={`${tm?.code}-${idx}`} className="flex items-center justify-between gap-3">
                <div className="flex items-center gap-3 min-w-0">
                  <TeamCrest team={tm} />
                  <div className="min-w-0">
                    <div className="font-bold text-sm sm:text-[15px] truncate group-hover:text-cyan-400 transition">
                      {tm?.name}
                    </div>
                    <div className="text-[10px] font-semibold text-slate-400 uppercase tracking-wider">
                      {tm?.code}
                    </div>
                  </div>
                </div>

                <div className="text-right shrink-0">
                  {hasBatted ? (
                    <>
                      <div className="font-mono font-extrabold text-base sm:text-lg tracking-tight">
                        {tm.score}
                      </div>
                      {tm.overs && tm.overs !== "-" && (
                        <div className="font-mono text-[11px] text-slate-400">
                          {tm.overs} ov
                        </div>
                      )}
                    </>
                  ) : (
                    <span className="text-xs font-medium text-slate-400 italic">Yet to bat</span>
                  )}
                </div>
              </div>
            );
          })}
        </Link>

        {/* Live Win-Probability Bar */}
        <div className="space-y-1">
          <div className="flex items-center justify-between text-[10px] font-mono text-slate-400">
            <span>{match.home_team?.code} {homeProb}%</span>
            <span className="uppercase tracking-widest text-[9px] text-slate-500">AI Win Prob</span>
            <span>{awayProb}% {match.away_team?.code}</span>
          </div>
          <div className="h-1.5 w-full rounded-full bg-slate-800/80 overflow-hidden flex">
            <div
              className="h-full transition-all duration-500"
              style={{ width: `${homeProb}%`, backgroundColor: match.home_team?.primary_color || "#00D9F5" }}
            />
            <div
              className="h-full transition-all duration-500"
              style={{ width: `${awayProb}%`, backgroundColor: match.away_team?.primary_color || "#00F5A0" }}
            />
          </div>
        </div>

        {/* Footer Status + Venue + Action */}
        <div className="pt-2.5 border-t border-slate-200/60 dark:border-white/10 flex items-center justify-between gap-2 text-xs">
          <span className="font-semibold text-emerald-600 dark:text-emerald-400 truncate">
            {match.status_text}
          </span>
          <Link
            href={`/matches/${match.id}`}
            className="text-[11px] font-bold text-slate-400 group-hover:text-cyan-400 flex items-center gap-1 shrink-0 transition"
          >
            <MapPin className="w-3 h-3" /> {match.city}
            <ArrowUpRight className="w-3.5 h-3.5" />
          </Link>
        </div>
      </div>
    </div>
  );
}
