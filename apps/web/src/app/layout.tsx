import type { Metadata } from "next";
import "./globals.css";
import { AppProvider } from "@/context/AppContext";
import Navbar from "@/components/Navbar";

export const metadata: Metadata = {
  title: "CricPulse AI — Every Ball. Every Insight. Every Possibility.",
  description:
    "AI-first cricket scores, ball-by-ball commentary, deep scorecards, DLS & win-probability analytics, IPL & ICC standings, and multilingual AI Cricket Assistant in English, Hindi, and Bengali.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className="dark" suppressHydrationWarning>
      <body className="antialiased">
        <AppProvider>
          <div className="min-h-[100dvh] flex flex-col">
            <Navbar />
            <main className="flex-1 w-full max-w-[1440px] mx-auto px-3 sm:px-6 py-5">
              {children}
            </main>
            <footer className="border-t border-slate-200/80 dark:border-slate-800/80 py-5 px-4 text-center text-xs text-slate-500 dark:text-slate-400">
              CricPulse AI · &ldquo;Every Ball. Every Insight. Every Possibility.&rdquo; · Transparent Analytics & Verified Tool-Grounded AI (EN · हिन्दी · বাংলা)
            </footer>
          </div>
        </AppProvider>
      </body>
    </html>
  );
}
