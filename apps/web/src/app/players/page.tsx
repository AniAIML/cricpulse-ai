"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { Search } from "lucide-react";
import { apiFetch } from "@/lib/api";

export default function PlayersDirectoryPage() {
  const [players, setPlayers] = useState<any[]>([]);
  const [q, setQ] = useState("");
  const [country, setCountry] = useState("ALL");

  useEffect(() => {
    const params = new URLSearchParams();
    if (q.trim()) params.set("q", q.trim());
    if (country !== "ALL") params.set("country", country);
    apiFetch(`/api/v1/players?${params.toString()}`)
      .then((d) => setPlayers(d.players || []))
      .catch(() => setPlayers([]));
  }, [q, country]);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-black">Player Intelligence Hub</h1>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            All-format career metrics, recent form, and role classifications
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-900 border border-slate-300 dark:border-slate-700">
            <Search className="w-3.5 h-3.5 text-slate-400" />
            <input
              type="text"
              value={q}
              onChange={(e) => setQ(e.target.value)}
              placeholder="Filter player..."
              className="bg-transparent text-xs focus:outline-none"
            />
          </div>
          {["ALL", "India", "Australia"].map((c) => (
            <button
              key={c}
              type="button"
              onClick={() => setCountry(c)}
              className={`px-3 py-1.5 rounded-lg text-xs font-bold ${
                country === c ? "bg-sky-500 text-white" : "pulse-card"
              }`}
            >
              {c}
            </button>
          ))}
        </div>
      </div>

      <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {players.map((p) => (
          <Link
            key={p.id}
            href={`/players/${p.id}`}
            className="pulse-card pulse-card-hover p-5 space-y-3 block"
          >
            <div className="flex items-center justify-between">
              <span className="px-2.5 py-0.5 rounded-full text-[10px] font-extrabold bg-sky-500/15 text-sky-400">
                {p.country}
              </span>
              <span className="font-mono text-xs text-slate-400">#{p.jersey_number || "-"}</span>
            </div>
            <div>
              <h2 className="text-base font-extrabold">{p.full_name}</h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                {p.playing_role} · {p.batting_style}
              </p>
            </div>
            <div className="grid grid-cols-3 gap-2 pt-2 border-t border-slate-200 dark:border-slate-800 text-center text-xs">
              {p.statistics?.slice(0, 3).map((s: any) => (
                <div key={s.format}>
                  <div className="text-[10px] text-slate-400">{s.format}</div>
                  <div className="font-mono font-bold">
                    {s.runs > 200 ? `${s.runs}r` : `${s.wickets}w`}
                  </div>
                </div>
              ))}
            </div>
          </Link>
        ))}
      </div>
    </div>
  );
}
