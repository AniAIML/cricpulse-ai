"use client";

import React, { createContext, useContext, useEffect, useState } from "react";
import { apiFetch, getStoredToken, setStoredToken } from "@/lib/api";
import { SupportedLanguage, UI_LABELS } from "@/lib/i18n";

export type ThemeSetting = "dark" | "light" | "system";

interface AppContextValue {
  theme: ThemeSetting;
  setTheme: (t: ThemeSetting) => void;
  language: SupportedLanguage;
  setLanguage: (l: SupportedLanguage) => void;
  t: (key: string) => string;
  user: any | null;
  refreshUser: () => Promise<void>;
  loginWithToken: (token: string, userObj: any) => void;
  logout: () => void;
  favoriteTeams: string[];
  toggleFavoriteTeam: (teamId: string) => Promise<void>;
}

const AppContext = createContext<AppContextValue>({
  theme: "dark",
  setTheme: () => {},
  language: "en",
  setLanguage: () => {},
  t: (k) => k,
  user: null,
  refreshUser: async () => {},
  loginWithToken: () => {},
  logout: () => {},
  favoriteTeams: [],
  toggleFavoriteTeam: async () => {},
});

function applyDomTheme(setting: ThemeSetting) {
  if (typeof window === "undefined") return;
  const prefersDark = window.matchMedia?.("(prefers-color-scheme: dark)")?.matches ?? true;
  const useDark = setting === "dark" || (setting === "system" && prefersDark);
  document.documentElement.classList.toggle("dark", useDark);
  document.documentElement.classList.toggle("light", !useDark);
}

export function AppProvider({ children }: { children: React.ReactNode }) {
  const [theme, setThemeState] = useState<ThemeSetting>("dark");
  const [language, setLanguageState] = useState<SupportedLanguage>("en");
  const [user, setUser] = useState<any | null>(null);
  const [favoriteTeams, setFavoriteTeams] = useState<string[]>(["tm-ind"]);

  const refreshUser = async () => {
    const token = getStoredToken();
    if (!token) {
      setUser(null);
      return;
    }
    try {
      const res = await apiFetch<{ user: any }>("/api/v1/auth/me");
      setUser(res.user);
      if (res.user?.preferences) {
        const p = res.user.preferences;
        if (p.preferred_language) setLanguageState(p.preferred_language);
        if (p.theme) {
          setThemeState(p.theme);
          applyDomTheme(p.theme);
        }
        if (Array.isArray(p.favorite_team_ids)) {
          setFavoriteTeams(p.favorite_team_ids);
        }
      }
    } catch {
      setStoredToken(null);
      setUser(null);
    }
  };

  useEffect(() => {
    const savedTheme = (window.localStorage.getItem("cricpulse_theme") as ThemeSetting | null) || "dark";
    setThemeState(savedTheme);
    applyDomTheme(savedTheme);

    const savedLang = (window.localStorage.getItem("cricpulse_lang") as SupportedLanguage | null) || "en";
    if (["en", "hi", "bn"].includes(savedLang)) setLanguageState(savedLang);

    const savedFavs = window.localStorage.getItem("cricpulse_fav_teams");
    if (savedFavs) {
      try {
        setFavoriteTeams(JSON.parse(savedFavs));
      } catch {
        // ignore
      }
    }
    void refreshUser();
  }, []);

  const setTheme = (next: ThemeSetting) => {
    setThemeState(next);
    if (typeof window !== "undefined") {
      window.localStorage.setItem("cricpulse_theme", next);
    }
    applyDomTheme(next);
  };

  const setLanguage = (next: SupportedLanguage) => {
    setLanguageState(next);
    if (typeof window !== "undefined") {
      window.localStorage.setItem("cricpulse_lang", next);
    }
  };

  const loginWithToken = (token: string, userObj: any) => {
    setStoredToken(token);
    setUser(userObj);
    if (userObj?.preferences?.favorite_team_ids) {
      setFavoriteTeams(userObj.preferences.favorite_team_ids);
    }
  };

  const logout = () => {
    setStoredToken(null);
    setUser(null);
  };

  const toggleFavoriteTeam = async (teamId: string) => {
    const next = favoriteTeams.includes(teamId)
      ? favoriteTeams.filter((id) => id !== teamId)
      : [...favoriteTeams, teamId];
    setFavoriteTeams(next);
    if (typeof window !== "undefined") {
      window.localStorage.setItem("cricpulse_fav_teams", JSON.stringify(next));
    }
    if (user) {
      try {
        await apiFetch("/api/v1/auth/preferences", {
          method: "PUT",
          body: JSON.stringify({
            preferred_language: language,
            theme,
            favorite_team_ids: next,
            favorite_player_ids: user.preferences?.favorite_player_ids || [],
            favorite_tournament_ids: user.preferences?.favorite_tournament_ids || [],
          }),
        });
      } catch {
        // ignore network hiccup
      }
    }
  };

  const t = (key: string) => UI_LABELS[language]?.[key] || UI_LABELS.en[key] || key;

  return (
    <AppContext.Provider
      value={{
        theme,
        setTheme,
        language,
        setLanguage,
        t,
        user,
        refreshUser,
        loginWithToken,
        logout,
        favoriteTeams,
        toggleFavoriteTeam,
      }}
    >
      {children}
    </AppContext.Provider>
  );
}

export function useApp() {
  return useContext(AppContext);
}
