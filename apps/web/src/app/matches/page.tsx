"use client";

import React, { useEffect, useState } from "react";
import MatchCard from "@/components/MatchCard";
import { apiFetch } from "@/lib/api";

export default function MatchesListPage() {
  const [statusFilter, setStatusFilter] = useState<string>("ALL");
  const [formatFilter, setFormatFilter] = useState<string>("ALL");
  const [matches, setMatches] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    const params = new URLSearchParams();
    if (statusFilter !== "ALL") params.set("status", statusFilter);
    if (formatFilter !== "ALL") params.set("format", formatFilter);
    apiFetch(`/api/v1/matches?${params.toString()}`)
      .then((d) => setMatches(d.items || []))
      .finally(() => setLoading(false));
  }, [statusFilter, formatFilter]);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-black">Cricket Match Centre</h1>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            International, IPL, ICC & Indian Domestic fixtures with live scorecards and AI telemetry
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          {["ALL", "LIVE", "UPCOMING", "COMPLETED"].map((st) => (
            <button
              key={st}
              type="button"
              onClick={() => setStatusFilter(st)}
              className={`px-3 py-1.5 rounded-lg text-xs font-bold border ${
                statusFilter === st
                  ? "bg-sky-500 text-white border-sky-400"
                  : "bg-slate-100 dark:bg-slate-900 border-slate-300 dark:border-slate-700"
              }`}
            >
              {st}
            </button>
          ))}
          {["ALL", "T20", "ODI", "TEST"].map((fmt) => (
            <button
              key={fmt}
              type="button"
              onClick={() => setFormatFilter(fmt)}
              className={`px-3 py-1.5 rounded-lg text-xs font-bold border ${
                formatFilter === fmt
                  ? "bg-emerald-500 text-white border-emerald-400"
                  : "bg-slate-100 dark:bg-slate-900 border-slate-300 dark:border-slate-700"
              }`}
            >
              {fmt === "ALL" ? "All Formats" : fmt}
            </button>
          ))}
        </div>
      </div>

      {loading ? (
        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4 animate-pulse">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-44 rounded-2xl bg-slate-200 dark:bg-slate-800" />
          ))}
        </div>
      ) : matches.length === 0 ? (
        <div className="pulse-card p-8 text-center text-sm text-slate-500">
          No matches match your selected status and format filters.
        </div>
      ) : (
        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
          {matches.map((m) => (
            <MatchCard key={m.id} match={m} />
          ))}
        </div>
      )}
    </div>
  );
}
