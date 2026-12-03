"use client";

import React, { useEffect, useState } from "react";
import { Newspaper } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useApp } from "@/context/AppContext";

export default function CricketNewsPage() {
  const { language } = useApp();
  const [news, setNews] = useState<any[]>([]);
  const [cat, setCat] = useState("ALL");

  useEffect(() => {
    const q = cat === "ALL" ? "" : `&category=${encodeURIComponent(cat)}`;
    apiFetch(`/api/v1/news?lang=${language}${q}`).then((d) => setNews(d.news || []));
  }, [language, cat]);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-black flex items-center gap-2">
            <Newspaper className="w-6 h-6 text-sky-400" /> Cricket News & Editorial Analysis
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Original CricPulse AI editorial match previews, player telemetry spotlights, and tournament updates
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          {["ALL", "Match Analysis", "Player Spotlight", "Tournament Update", "Match Preview"].map((c) => (
            <button
              key={c}
              type="button"
              onClick={() => setCat(c)}
              className={`px-3 py-1.5 rounded-lg text-xs font-bold ${
                cat === c ? "bg-sky-500 text-white" : "pulse-card"
              }`}
            >
              {c}
            </button>
          ))}
        </div>
      </div>

      <div className="grid md:grid-cols-2 gap-5">
        {news.map((item) => (
          <article key={item.id} className="pulse-card p-6 space-y-3">
            <div className="flex items-center justify-between text-xs">
              <span className="px-2.5 py-0.5 rounded bg-emerald-500/15 text-emerald-400 font-extrabold">
                {item.category}
              </span>
              <span className="text-slate-400">{new Date(item.published_at).toLocaleDateString()}</span>
            </div>
            <h2 className="text-lg font-extrabold leading-snug">{item.localized_title}</h2>
            <p className="text-xs sm:text-sm text-slate-600 dark:text-slate-300 leading-relaxed">
              {item.localized_summary}
            </p>
            <div className="pt-2 border-t border-slate-200 dark:border-slate-800 flex items-center justify-between text-[11px] text-slate-400">
              <span>By {item.author}</span>
              <span>Source: {item.source_attribution}</span>
            </div>
          </article>
        ))}
      </div>
    </div>
  );
}
