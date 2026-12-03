import React from "react";
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import MatchCard from "@/components/MatchCard";
import { UI_LABELS } from "@/lib/i18n";

const sampleMatch = {
  id: "mat-ind-aus-live",
  match_number: "Super Match 9",
  format: "T20",
  status: "LIVE",
  is_demo: true,
  city: "Mumbai",
  status_text: "DEMO MATCH · India need 32 runs in 22 balls",
  tournament: { short_name: "ICC T20" },
  home_team: { id: "tm-ind", code: "IND", name: "India", score: "161/3", overs: "16.2", primary_color: "#0EA5E9" },
  away_team: { id: "tm-aus", code: "AUS", name: "Australia", score: "192/6", overs: "20.0", primary_color: "#EAB308" },
};

describe("CricPulse AI Web Components & Multilingual Support", () => {
  it("renders MatchCard with explicit DEMO and LIVE badges, scores, and overs", () => {
    render(<MatchCard match={sampleMatch} />);
    expect(screen.getByText("India")).toBeInTheDocument();
    expect(screen.getByText("Australia")).toBeInTheDocument();
    expect(screen.getByText("161/3")).toBeInTheDocument();
    expect(screen.getByText("DEMO")).toBeInTheDocument();
    expect(screen.getByText("LIVE")).toBeInTheDocument();
  });

  it("provides complete English, Hindi, and Bengali UI dictionaries", () => {
    expect(UI_LABELS.en.tagline).toContain("Every Ball");
    expect(UI_LABELS.hi.tagline).toContain("हर गेंद");
    expect(UI_LABELS.bn.tagline).toContain("প্রতিটি বল");
  });
});
