"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { Trophy } from "lucide-react";
import { apiFetch } from "@/lib/api";

export default function TournamentsListPage() {
  const [tournaments, setTournaments] = useState<any[]>([]);

  useEffect(() => {
    apiFetch("/api/v1/tournaments").then((d) => setTournaments(d.tournaments || []));
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-black flex items-center gap-2">
          <Trophy className="w-6 h-6 text-amber-400" /> Tournament & Series Centre
        </h1>
        <p className="text-xs text-slate-500 dark:text-slate-400">
          IPL, ICC Championships, Bilateral Trophies, World Test Championship, and Ranji Trophy
        </p>
      </div>

      <div className="grid md:grid-cols-2 gap-5">
        {tournaments.map((tr) => (
          <Link
            key={tr.id}
            href={`/tournaments/${tr.id}`}
            className="pulse-card pulse-card-hover p-5 space-y-3 block"
          >
            <div className="flex items-center justify-between text-xs">
              <span className="px-2.5 py-0.5 rounded bg-sky-500/15 text-sky-400 font-extrabold">
                {tr.category} · {tr.format}
              </span>
              {tr.is_demo && (
                <span className="px-2 py-0.5 rounded bg-amber-500/15 text-amber-400 text-[10px] font-bold">
                  DEMO
                </span>
              )}
            </div>
            <h2 className="text-lg font-extrabold">{tr.name}</h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">{tr.qualification_notes}</p>
          </Link>
        ))}
      </div>
    </div>
  );
}
