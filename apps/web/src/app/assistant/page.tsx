"use client";

import React, { useEffect, useState } from "react";
import { Bot, Clock, Send, Sparkles, Wrench } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useApp } from "@/context/AppContext";

const SUGGESTED_QUESTIONS: Record<string, string[]> = {
  en: [
    "Can India win this match and what is the required run rate?",
    "Why is the batting team holding momentum right now?",
    "Compare Virat Kohli and Rohit Sharma across ODI and T20I.",
    "Who is performing best in the tournament and what are qualification chances?",
    "Explain DLS in simple language with a rain target example.",
    "Summarize the current match situation.",
  ],
  hi: [
    "क्या भारत यह मैच जीत सकता है और आवश्यक रन रेट क्या है?",
    "विराट कोहली और रोहित शर्मा के रिकॉर्ड की तुलना करें।",
    "DLS नियम को सरल हिंदी में समझाएं।",
    "टूर्नामेंट पॉइंट्स टेबल और क्वालिफिकेशन समीकरण बताएं।",
  ],
  bn: [
    "ভারত কি এই ম্যাচ জিততে পারে এবং প্রয়োজনীয় রান রেট কত?",
    "বিরাট কোহলি এবং রোহিত শর্মার পরিসংখ্যান তুলনা করুন।",
    "সহজ বাংলায় DLS নিয়ম ব্যাখ্যা করুন।",
  ],
};

export default function AiCricketAssistantPage() {
  const { language, setLanguage, user } = useApp();
  const [matches, setMatches] = useState<any[]>([]);
  const [selectedMatchId, setSelectedMatchId] = useState<string>("mat-ind-aus-live");
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [savedConvs, setSavedConvs] = useState<any[]>([]);
  const [messages, setMessages] = useState<any[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [quotaRemaining, setQuotaRemaining] = useState<number | null>(null);
  const [llmConfigured, setLlmConfigured] = useState<boolean | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const mParam = params.get("match");
    if (mParam) setSelectedMatchId(mParam);

    apiFetch("/api/v1/matches").then((d) => setMatches(d.items || []));
    if (user) {
      apiFetch("/api/v1/ai/conversations")
        .then((d) => setSavedConvs(d.conversations || []))
        .catch(() => undefined);
    }
  }, [user]);

  const askQuestion = async (qText: string) => {
    if (!qText.trim() || loading) return;
    setLoading(true);
    setError(null);
    try {
      const res = await apiFetch("/api/v1/ai/chat", {
        method: "POST",
        body: JSON.stringify({
          question: qText.trim(),
          language,
          match_id: selectedMatchId || null,
          conversation_id: conversationId,
        }),
      });
      setConversationId(res.conversation_id);
      setMessages(res.messages || []);
      setQuotaRemaining(res.remaining_daily_quota);
      setLlmConfigured(res.llm_configured);
      setInput("");
      if (user) {
        apiFetch("/api/v1/ai/conversations")
          .then((d) => setSavedConvs(d.conversations || []))
          .catch(() => undefined);
      }
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const loadSavedConv = async (id: string) => {
    try {
      const res = await apiFetch(`/api/v1/ai/conversations/${id}`);
      setConversationId(res.id);
      setMessages(res.messages || []);
    } catch {
      // ignore
    }
  };

  return (
    <div className="grid lg:grid-cols-12 gap-6 items-start">
      {/* Left Context & History Sidebar */}
      <div className="lg:col-span-4 space-y-4">
        <div className="pulse-card p-5 space-y-4">
          <div className="flex items-center gap-2">
            <Bot className="w-5 h-5 text-sky-400" />
            <h1 className="text-lg font-black">CricPulse AI Assistant</h1>
          </div>
          <p className="text-xs text-slate-500 dark:text-slate-400 leading-relaxed">
            Grounded strictly in verified backend scorecards, career statistics, and Python analytics tools — zero hallucinated scores.
          </p>

          <div className="space-y-2 text-xs">
            <label className="block font-bold text-slate-400">Match Context</label>
            <select
              value={selectedMatchId}
              onChange={(e) => setSelectedMatchId(e.target.value)}
              className="w-full px-3 py-2 rounded-lg bg-slate-100 dark:bg-slate-900 border border-slate-700 font-semibold"
            >
              {matches.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.home_team.code} vs {m.away_team.code} ({m.status}{m.is_demo ? " · DEMO" : ""})
                </option>
              ))}
            </select>
          </div>

          <div className="space-y-2 text-xs">
            <label className="block font-bold text-slate-400">Response Language</label>
            <div className="grid grid-cols-3 gap-2">
              {(
                [
                  ["en", "English"],
                  ["hi", "हिन्दी"],
                  ["bn", "বাংলা"],
                ] as const
              ).map(([code, label]) => (
                <button
                  key={code}
                  type="button"
                  onClick={() => setLanguage(code)}
                  className={`py-1.5 rounded-lg font-bold border ${
                    language === code
                      ? "bg-sky-500 text-white border-sky-400"
                      : "bg-slate-100 dark:bg-slate-900 border-slate-700"
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>
          </div>

          {quotaRemaining !== null && (
            <div className="text-[11px] text-slate-400 font-mono">
              Remaining Daily Questions: <strong className="text-emerald-400">{quotaRemaining}</strong>
            </div>
          )}

          {llmConfigured === false && (
            <div className="p-3 rounded-xl bg-amber-500/10 border border-amber-500/35 text-[11px] text-amber-400">
              No external LLM key configured — using CricPulse&apos;s verified deterministic cricket synthesizer. Add <code>GEMINI_API_KEY</code> or <code>OPENAI_API_KEY</code> in <code>.env</code> anytime.
            </div>
          )}
        </div>

        {savedConvs.length > 0 && (
          <div className="pulse-card p-4 space-y-2">
            <h2 className="text-xs font-extrabold uppercase text-slate-400">Chat History</h2>
            <div className="space-y-1.5">
              {savedConvs.map((c) => (
                <button
                  key={c.id}
                  type="button"
                  onClick={() => void loadSavedConv(c.id)}
                  className="w-full text-left px-3 py-2 rounded-lg hover:bg-sky-500/10 text-xs truncate"
                >
                  {c.title}
                </button>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Right Chat Stream */}
      <div className="lg:col-span-8 pulse-card p-5 flex flex-col h-[640px]">
        <div className="flex items-center justify-between pb-3 border-b border-slate-200 dark:border-slate-800">
          <div className="text-xs font-bold text-sky-400 flex items-center gap-1.5">
            <Sparkles className="w-4 h-4" /> Verified Tool-Calling Cricket Analyst ({language.toUpperCase()})
          </div>
          <button
            type="button"
            onClick={() => {
              setConversationId(null);
              setMessages([]);
            }}
            className="text-xs text-slate-400 hover:text-sky-400"
          >
            + New Thread
          </button>
        </div>

        {error && (
          <div className="my-2 p-3 rounded-lg bg-rose-500/15 border border-rose-500/40 text-xs text-rose-400">
            {error}
          </div>
        )}

        <div className="flex-1 overflow-y-auto py-4 space-y-3 pr-1">
          {messages.length === 0 ? (
            <div className="space-y-3">
              <p className="text-xs text-slate-400">
                Select a suggested cricket prompt or type your own question:
              </p>
              <div className="grid sm:grid-cols-2 gap-2.5">
                {(SUGGESTED_QUESTIONS[language] || SUGGESTED_QUESTIONS.en).map((sq) => (
                  <button
                    key={sq}
                    type="button"
                    onClick={() => void askQuestion(sq)}
                    className="p-3 rounded-xl bg-slate-100 dark:bg-slate-900/85 hover:border-sky-500/50 border border-slate-200 dark:border-slate-800 text-left text-xs font-medium transition"
                  >
                    {sq}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            messages.map((m) => (
              <div
                key={m.id}
                className={`p-4 rounded-2xl text-xs sm:text-sm whitespace-pre-wrap leading-relaxed ${
                  m.role === "user"
                    ? "bg-sky-500/15 border border-sky-500/30 ml-8"
                    : "bg-slate-100 dark:bg-slate-900/90 border border-slate-200 dark:border-slate-800 mr-4"
                }`}
              >
                {m.role === "assistant" && (
                  <div className="flex flex-wrap items-center justify-between gap-2 mb-2 text-[10px] font-mono text-emerald-400">
                    <span className="flex items-center gap-1">
                      <Wrench className="w-3 h-3" /> {m.provider_used} · Tools: {(m.tools_used || []).join(", ")}
                    </span>
                    {m.created_at && (
                      <span className="text-slate-400 flex items-center gap-1">
                        <Clock className="w-3 h-3" /> {new Date(m.created_at).toLocaleTimeString()}
                      </span>
                    )}
                  </div>
                )}
                {m.content}
              </div>
            ))
          )}
          {loading && (
            <div className="text-xs text-sky-400 animate-pulse px-2">
              Retrieving verified match telemetry, player stats, and calculating win probability…
            </div>
          )}
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            void askQuestion(input);
          }}
          className="pt-3 border-t border-slate-200 dark:border-slate-800 flex gap-2"
        >
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask about RRR, win probability, Virat vs Rohit, DLS, or points table..."
            className="flex-1 px-4 py-2.5 rounded-xl bg-slate-100 dark:bg-slate-900 border border-slate-300 dark:border-slate-700 text-xs sm:text-sm focus:outline-none focus:border-sky-500"
          />
          <button
            type="submit"
            disabled={loading || !input.trim()}
            className="btn-electric px-5 py-2.5 rounded-xl text-xs flex items-center gap-1.5 disabled:opacity-50"
          >
            <Send className="w-3.5 h-3.5" /> Ask
          </button>
        </form>
      </div>
    </div>
  );
}
