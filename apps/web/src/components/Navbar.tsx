"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Activity,
  Bell,
  Bot,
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
} from "lucide-react";
import { useApp, ThemeSetting } from "@/context/AppContext";
import { SupportedLanguage } from "@/lib/i18n";

export default function Navbar() {
  const pathname = usePathname();
  const { theme, setTheme, language, setLanguage, t, user, logout } = useApp();
  const [mobileOpen, setMobileOpen] = useState(false);

  const links = [
    { href: "/", label: t("home"), icon: Activity },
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
    <header className="sticky top-0 z-40 border-b border-slate-200/80 dark:border-sky-500/20 bg-white/90 dark:bg-[#050B16]/90 backdrop-blur-md">
      <div className="max-w-[1440px] mx-auto px-3 sm:px-6 h-16 flex items-center justify-between gap-3">
        {/* Brand */}
        <Link href="/" className="flex items-center gap-2.5 shrink-0">
          <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-sky-500 to-emerald-500 flex items-center justify-center text-white font-black text-base shadow-md">
            CP
          </div>
          <div className="leading-tight">
            <span className="font-black text-base tracking-tight brand-gradient-text block">
              CricPulse AI
            </span>
            <span className="text-[10px] text-slate-500 dark:text-slate-400 hidden sm:block">
              Every Ball. Every Insight.
            </span>
          </div>
        </Link>

        {/* Desktop Nav */}
        <nav className="hidden xl:flex items-center gap-1">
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
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold flex items-center gap-1.5 transition ${
                  active
                    ? "bg-sky-500/15 text-sky-600 dark:text-sky-300 border border-sky-500/35"
                    : "text-slate-600 dark:text-slate-300 hover:bg-slate-500/10"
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
              className="px-3 py-1.5 rounded-lg text-xs font-bold bg-emerald-500/15 text-emerald-500 border border-emerald-500/30"
            >
              {t("admin")}
            </Link>
          )}
        </nav>

        {/* Right Controls: Language (EN/HI/BN), Theme (Dark/Light/System), Notifications, Auth */}
        <div className="flex items-center gap-2 shrink-0">
          <select
            aria-label="Select Language"
            value={language}
            onChange={(e) => setLanguage(e.target.value as SupportedLanguage)}
            className="px-2 py-1.5 rounded-lg text-xs font-bold bg-slate-100 dark:bg-slate-900 border border-slate-300 dark:border-slate-700"
          >
            <option value="en">EN</option>
            <option value="hi">हिन्दी</option>
            <option value="bn">বাংলা</option>
          </select>

          <button
            type="button"
            onClick={cycleTheme}
            title={`Theme: ${theme} (Click to switch Dark / Light / System)`}
            className="p-2 rounded-lg bg-slate-100 dark:bg-slate-900 border border-slate-300 dark:border-slate-700 text-sky-500"
          >
            {theme === "dark" ? (
              <Moon className="w-4 h-4" />
            ) : theme === "light" ? (
              <Sun className="w-4 h-4 text-amber-500" />
            ) : (
              <Laptop className="w-4 h-4 text-emerald-500" />
            )}
          </button>

          <Link
            href="/notifications"
            title="Match Alerts & Notifications"
            className="p-2 rounded-lg bg-slate-100 dark:bg-slate-900 border border-slate-300 dark:border-slate-700"
          >
            <Bell className="w-4 h-4 text-emerald-500" />
          </Link>

          {user ? (
            <div className="flex items-center gap-1.5">
              <Link
                href="/profile"
                className="hidden sm:flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-sky-500/15 border border-sky-500/30 text-xs font-bold text-sky-600 dark:text-sky-300"
              >
                <User className="w-3.5 h-3.5" />
                <span>{user.username}</span>
              </Link>
              <button
                type="button"
                onClick={logout}
                title="Logout"
                className="p-2 rounded-lg bg-slate-100 dark:bg-slate-900 border border-slate-300 dark:border-slate-700 text-rose-500"
              >
                <LogOut className="w-4 h-4" />
              </button>
            </div>
          ) : (
            <Link href="/login" className="btn-electric px-3.5 py-1.5 rounded-lg text-xs">
              {t("signIn")}
            </Link>
          )}

          <button
            type="button"
            onClick={() => setMobileOpen(!mobileOpen)}
            className="xl:hidden p-2 rounded-lg bg-slate-100 dark:bg-slate-900 border border-slate-300 dark:border-slate-700"
          >
            {mobileOpen ? <X className="w-4 h-4" /> : <Menu className="w-4 h-4" />}
          </button>
        </div>
      </div>

      {mobileOpen && (
        <div className="xl:hidden border-t border-slate-200 dark:border-slate-800 bg-white dark:bg-[#050B16] px-4 py-3 grid grid-cols-2 sm:grid-cols-4 gap-2">
          {links.map((item) => {
            const Icon = item.icon;
            return (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setMobileOpen(false)}
                className="px-3 py-2 rounded-lg text-xs font-semibold bg-slate-100 dark:bg-slate-900 flex items-center gap-2"
              >
                <Icon className="w-4 h-4 text-sky-500" />
                {item.label}
              </Link>
            );
          })}
          <Link
            href="/admin"
            onClick={() => setMobileOpen(false)}
            className="px-3 py-2 rounded-lg text-xs font-semibold bg-emerald-500/15 text-emerald-500 flex items-center gap-2"
          >
            <Shield className="w-4 h-4" /> Admin Console
          </Link>
        </div>
      )}
    </header>
  );
}
