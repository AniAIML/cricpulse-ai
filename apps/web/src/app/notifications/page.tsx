"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { Bell, Check } from "lucide-react";
import { apiFetch } from "@/lib/api";

export default function NotificationsPage() {
  const [items, setItems] = useState<any[]>([]);

  const load = () => {
    apiFetch("/api/v1/notifications").then((d) => setItems(d.notifications || []));
  };

  useEffect(() => {
    load();
  }, []);

  const markRead = async (id: string) => {
    await apiFetch(`/api/v1/notifications/${id}/read`, { method: "POST" });
    load();
  };

  return (
    <div className="max-w-3xl mx-auto space-y-5">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-black flex items-center gap-2">
          <Bell className="w-6 h-6 text-emerald-400" /> Match Event Notifications
        </h1>
        <Link href="/profile" className="text-xs font-bold text-sky-400 hover:underline">
          Alert Preferences →
        </Link>
      </div>

      <div className="space-y-3">
        {items.map((n) => (
          <div
            key={n.id}
            className={`pulse-card p-4 flex items-start justify-between gap-3 ${
              n.is_read ? "opacity-70" : "border-sky-500/40"
            }`}
          >
            <div className="space-y-1">
              <span className="text-[10px] font-extrabold px-2 py-0.5 rounded bg-sky-500/15 text-sky-400">
                {n.event_type}
              </span>
              <h2 className="font-bold text-sm">{n.title}</h2>
              <p className="text-xs text-slate-400">{n.body}</p>
            </div>
            {!n.is_read && (
              <button
                type="button"
                onClick={() => void markRead(n.id)}
                className="px-2.5 py-1 rounded-lg bg-emerald-500/15 text-emerald-400 text-xs font-bold flex items-center gap-1 shrink-0"
              >
                <Check className="w-3.5 h-3.5" /> Read
              </button>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
