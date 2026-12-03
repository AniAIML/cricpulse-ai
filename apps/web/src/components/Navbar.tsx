"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Activity,
  Bell,
  Bot,
  Flame,
  Laptop,
  LogOut,
  Menu,
  Moon,
  Newspaper,
  Scale,
  Shield,
  Sun,
  Trophy,
  User,
  Users,
  X,
  Zap,
} from "lucide-react";
import { useApp, ThemeSetting } from "@/context/AppContext";
import { SupportedLanguage } from "@/lib/i18n";

export default function Navbar() {
  const pathname = usePathname();
  const { theme, setTheme, language, setLanguage, t, user, logout } = useApp();
  const [mobileOpen, setMobileOpen] = useState(false);

  const links = [
    { href: "/", label: t("home"), icon: Flame },
    { href: "/matches", label: t("matches"), icon: Activity },
    { href: "/tournaments", label: t("tournaments"), icon: Trophy },
    { href: "/players", label: t("players"), icon: Users },
    { href: "/teams", label: t("teams"), icon: Shield },
    { href: "/compare", label: t("compare"), icon: Scale },
    { href: "/assistant", label: t("aiAssistant"), icon: Bot },
    { href: "/news", label: t("news"), icon: Newspaper },
  ];

  const cycleTheme = () => {
    const order: ThemeSetting[] = ["dark", "light", "system"];
    setTheme(order[(order.indexOf(theme) + 1) % order.length]);
  };

  return (
    <header className="sticky top-0 z-50 border-b border-slate-200/70 dark:border-white/10 bg-white/85 dark:bg-[#030712]/80 backdrop-blur-xl">
      <div className="max-w-[1440px] mx-auto px-3 sm:px-6 h-16 flex items-center justify-between gap-3">
        {/* Brand Emblem */}
        <Link href="/" className="flex items-center gap-3 shrink-0 group">
          <div className="relative w-10 h-10 rounded-2xl bg-gradient-to-br from-[#00D9F5] via-[#0EA5E9] to-[#00F5A0] p-[1.5px] shadow-lg shadow-cyan-500/25 group-hover:scale-105 transition">
            <div className="w-full h-full rounded-[14px] bg-[#030712] flex items-center justify-center">
              <Zap className="w-5 h-5 text-[#00F5A0] fill-current" />
            </div>
          </div>
          <div className="leading-tight">
            <div className="flex items-center gap-2">
              <span className="font-display font-bold text-lg tracking-tight brand-gradient-text">
                CRICPULSE
              </span>
              <span className="px-1.5 py-0.5 rounded-md text-[9px] font-black bg-cyan-500/15 text-cyan-400 border border-cyan-500/30">
                AI
              </span>
            </div>
            <span className="text-[10px] text-slate-500 dark:text-slate-400 hidden sm:block">
              Live Telemetry · Bedrock Intelligence
            </span>
          </div>
        </Link>

        {/* Pill Navigation */}
        <nav className="hidden xl:flex items-center gap-1 p-1 rounded-2xl bg-slate-100/80 dark:bg-white/[0.04] border border-slate-200/80 dark:border-white/10">
          {links.map((item) => {
            const Icon = item.icon;
            const active =
              item.href === "/"
                ? pathname === "/"
                : pathname === item.href || pathname.startsWith(`${item.href}/`);
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`px-3 py-1.5 rounded-xl text-xs font-bold flex items-center gap-1.5 transition ${
                  active
                    ? "bg-gradient-to-r from-cyan-500/20 to-emerald-500/20 text-cyan-600 dark:text-cyan-300 border border-cyan-400/40 shadow-sm"
                    : "text-slate-600 dark:text-slate-300 hover:text-cyan-400 hover:bg-white/5"
                }`}
              >
                <Icon className="w-3.5 h-3.5" />
                {item.label}
              </Link>
            );
          })}
          {user?.role === "ADMIN" && (
            <Link
              href="/admin"
              className="px-3 py-1.5 rounded-xl text-xs font-extrabold bg-emerald-500/20 text-emerald-400 border border-emerald-500/35"
            >
              {t("admin")}
            </Link>
          )}
        </nav>

        {/* Right Controls */}
        <div className="flex items-center gap-2 shrink-0">
          <div className="hidden sm:flex items-center p-0.5 rounded-xl bg-slate-100 dark:bg-white/[0.05] border border-slate-300/70 dark:border-white/10 text-[11px] font-bold">
            {(
              [
                ["en", "EN"],
                ["hi", "हिं"],
                ["bn", "বাং"],
              ] as const
            ).map(([code, lbl]) => (
              <button
                key={code}
                type="button"
                onClick={() => setLanguage(code as SupportedLanguage)}
                className={`px-2 py-1 rounded-lg transition ${
                  language === code
                    ? "bg-cyan-500 text-slate-950 font-extrabold"
                    : "text-slate-500 dark:text-slate-400 hover:text-white"
                }`}
              >
                {lbl}
              </button>
            ))}
          </div>

          <button
            type="button"
            onClick={cycleTheme}
            title={`Theme: ${theme}`}
            className="p-2 rounded-xl bg-slate-100 dark:bg-white/[0.05] border border-slate-300/70 dark:border-white/10 text-cyan-500 hover:border-cyan-400/50 transition"
          >
            {theme === "dark" ? (
              <Moon className="w-4 h-4" />
            ) : theme === "light" ? (
              <Sun className="w-4 h-4 text-amber-500" />
            ) : (
              <Laptop className="w-4 h-4 text-emerald-400" />
            )}
          </button>

          <Link
            href="/notifications"
            title="Match Alerts"
            className="p-2 rounded-xl bg-slate-100 dark:bg-white/[0.05] border border-slate-300/70 dark:border-white/10 hover:border-emerald-400/50 transition"
          >
            <Bell className="w-4 h-4 text-emerald-400" />
          </Link>

          {user ? (
            <div className="flex items-center gap-1.5">
              <Link
                href="/profile"
                className="hidden sm:flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-cyan-500/15 border border-cyan-500/35 text-xs font-bold text-cyan-400"
              >
                <User className="w-3.5 h-3.5" />
                <span>{user.username}</span>
              </Link>
              <button
                type="button"
                onClick={logout}
                title="Logout"
                className="p-2 rounded-xl bg-slate-100 dark:bg-white/[0.05] border border-slate-300/70 dark:border-white/10 text-rose-400"
              >
                <LogOut className="w-4 h-4" />
              </button>
            </div>
          ) : (
            <Link href="/login" className="btn-electric px-4 py-2 rounded-xl text-xs">
              {t("signIn")}
            </Link>
          )}

          <button
            type="button"
            onClick={() => setMobileOpen(!mobileOpen)}
            className="xl:hidden p-2 rounded-xl bg-slate-100 dark:bg-white/[0.05] border border-slate-300/70 dark:border-white/10"
          >
            {mobileOpen ? <X className="w-4 h-4" /> : <Menu className="w-4 h-4" />}
          </button>
        </div>
      </div>

      {mobileOpen && (
        <div className="xl:hidden border-t border-slate-200 dark:border-white/10 bg-white dark:bg-[#050B16] px-4 py-3 grid grid-cols-2 sm:grid-cols-4 gap-2">
          {links.map((item) => {
            const Icon = item.icon;
            return (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setMobileOpen(false)}
                className="px-3 py-2.5 rounded-xl text-xs font-bold bg-slate-100 dark:bg-white/[0.04] flex items-center gap-2"
              >
                <Icon className="w-4 h-4 text-cyan-400" />
                {item.label}
              </Link>
            );
          })}
          <Link
            href="/admin"
            onClick={() => setMobileOpen(false)}
            className="px-3 py-2.5 rounded-xl text-xs font-bold bg-emerald-500/15 text-emerald-400 flex items-center gap-2"
          >
            <Shield className="w-4 h-4" /> Admin Console
          </Link>
        </div>
      )}
    </header>
  );
}
