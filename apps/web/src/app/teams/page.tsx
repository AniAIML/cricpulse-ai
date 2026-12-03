"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { apiFetch } from "@/lib/api";

export default function TeamsListPage() {
  const [teams, setTeams] = useState<any[]>([]);
  const [filter, setFilter] = useState("ALL");

  useEffect(() => {
    const q = filter === "ALL" ? "" : `?team_type=${filter}`;
    apiFetch(`/api/v1/teams${q}`).then((d) => setTeams(d.teams || []));
  }, [filter]);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-black">Teams & Franchises</h1>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            National squads, IPL franchises, and Indian domestic giants
          </p>
        </div>
        <div className="flex gap-2">
          {["ALL", "INTERNATIONAL", "IPL", "DOMESTIC"].map((tp) => (
            <button
              key={tp}
              type="button"
              onClick={() => setFilter(tp)}
              className={`px-3 py-1.5 rounded-lg text-xs font-bold ${
                filter === tp ? "bg-sky-500 text-white" : "pulse-card"
              }`}
            >
              {tp}
            </button>
          ))}
        </div>
      </div>

      <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {teams.map((tm) => (
          <Link
            key={tm.id}
            href={`/teams/${tm.id}`}
            className="pulse-card pulse-card-hover p-5 space-y-3 block"
          >
            <div className="flex items-center justify-between">
              <span
                className="w-11 h-11 rounded-xl text-white font-black text-sm flex items-center justify-center"
                style={{ backgroundColor: tm.primary_color }}
              >
                {tm.code}
              </span>
              <span className="text-xs font-bold text-amber-400">
                {tm.titles_won} Major Titles
              </span>
            </div>
            <div>
              <h2 className="font-extrabold text-base">{tm.name}</h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Captain: {tm.captain_name} · Home: {tm.home_ground}
              </p>
            </div>
            <div className="flex gap-1.5">
              {tm.recent_results?.map((r: string, i: number) => (
                <span
                  key={i}
                  className={`w-6 h-6 rounded text-[10px] font-black flex items-center justify-center text-white ${
                    r === "W" ? "bg-emerald-600" : r === "L" ? "bg-rose-600" : "bg-slate-600"
                  }`}
                >
                  {r}
                </span>
              ))}
            </div>
          </Link>
        ))}
      </div>
    </div>
  );
}
