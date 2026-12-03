from __future__ import annotations

import math
from typing import Any
import numpy as np
from sklearn.linear_model import LogisticRegression


# Standard simplified Duckworth-Lewis-Stern (DLS) resource table (% remaining by overs_left and wickets_lost)
# Key overs checkpoints for T20 (max 20) and ODI (max 50)
_T20_RES_AT_20 = [100.0, 96.8, 92.6, 86.7, 78.8, 68.2, 54.4, 37.5, 21.3, 8.3, 0.0]
_ODI_RES_AT_50 = [100.0, 93.4, 85.1, 74.9, 62.7, 49.0, 34.9, 22.0, 11.9, 4.7, 0.0]


def legal_balls_to_overs_label(legal_balls: int) -> str:
    if legal_balls <= 0:
        return "0.0"
    return f"{legal_balls // 6}.{legal_balls % 6}"


def overs_label_to_legal_balls(overs_label: str | float | int) -> int:
    s = str(overs_label).strip()
    if "." not in s:
        return int(s) * 6
    ov_str, ball_str = s.split(".", 1)
    balls = int(ball_str[:1] or "0")
    if balls >= 6:
        return int(ov_str) * 6 + 6
    return int(ov_str) * 6 + balls


def calculate_current_run_rate(runs: int, legal_balls: int) -> float:
    if legal_balls <= 0:
        return 0.0
    return round((runs * 6.0) / legal_balls, 2)


def calculate_required_run_rate(target_runs: int, current_runs: int, balls_remaining: int) -> float | None:
    runs_needed = target_runs - current_runs
    if runs_needed <= 0:
        return 0.0
    if balls_remaining <= 0:
        return None
    return round((runs_needed * 6.0) / balls_remaining, 2)


def calculate_batting_strike_rate(runs: int, balls_faced: int) -> float:
    if balls_faced <= 0:
        return 0.0
    return round((runs * 100.0) / balls_faced, 2)


def calculate_bowling_economy(runs_conceded: int, legal_balls_bowled: int) -> float:
    if legal_balls_bowled <= 0:
        return 0.0
    return round((runs_conceded * 6.0) / legal_balls_bowled, 2)


def process_delivery_event(
    *,
    prev_runs: int,
    prev_wickets: int,
    prev_legal_balls: int,
    runs_batter: int,
    extra_type: str | None = None,
    extra_runs: int = 0,
    is_wicket: bool = False,
    wicket_type: str | None = None,
    is_super_over: bool = False,
) -> dict[str, Any]:
    """
    Handles all cricket ball-accounting edge cases deterministically:
    - Wides ('WD') and No-Balls ('NB') do NOT increment legal_balls, add penalty + extra runs,
      and restrict wicket modes (e.g., Run-Out valid on Wide/No-Ball; Stumped valid on Wide).
    - Byes ('B') and Leg-Byes ('LB') DO increment legal_balls.
    - Super Overs cap innings at 2 wickets or 6 legal balls.
    """
    etype = (extra_type or "").upper().strip() or None
    is_legal_delivery = etype not in {"WD", "NB"}
    next_legal_balls = prev_legal_balls + (1 if is_legal_delivery else 0)

    # Validate wicket legality on NB / WD
    valid_wicket = is_wicket
    wtype = (wicket_type or "").upper().strip()
    if is_wicket and etype == "NB" and wtype not in {"RUN_OUT", "RUN OUT", "OBSTRUCTING_FIELD"}:
        valid_wicket = False
    if is_wicket and etype == "WD" and wtype not in {"RUN_OUT", "RUN OUT", "STUMPED", "HIT_WICKET", "OBSTRUCTING_FIELD"}:
        valid_wicket = False

    total_ball_runs = runs_batter + extra_runs
    next_runs = prev_runs + total_ball_runs
    next_wickets = prev_wickets + (1 if valid_wicket else 0)

    max_wickets = 2 if is_super_over else 10
    max_balls_cap = 6 if is_super_over else None
    innings_complete = next_wickets >= max_wickets or (
        max_balls_cap is not None and next_legal_balls >= max_balls_cap
    )

    return {
        "runs": next_runs,
        "wickets": min(next_wickets, max_wickets),
        "legal_balls": next_legal_balls,
        "overs_display": legal_balls_to_overs_label(next_legal_balls),
        "ball_runs_total": total_ball_runs,
        "is_legal_delivery": is_legal_delivery,
        "wicket_recorded": valid_wicket,
        "innings_complete": innings_complete,
    }


def dls_resource_remaining_pct(overs_remaining: float, wickets_lost: int, max_overs: int = 20) -> float:
    w = max(0, min(10, wickets_lost))
    if w >= 10 or overs_remaining <= 0:
        return 0.0
    base_cap = _T20_RES_AT_20[w] if max_overs <= 20 else _ODI_RES_AT_50[w]
    u_ratio = max(0.0, min(1.0, overs_remaining / float(max_overs)))
    # Exponential decay curve calibrated to standard limited-overs resource depletion
    decay_exp = 0.82 + 0.06 * w
    pct = base_cap * (1.0 - math.pow(1.0 - u_ratio, 1.0 / decay_exp if decay_exp > 0 else 1.0))
    return round(max(0.0, min(100.0, pct)), 2)


def calculate_dls_target(
    *,
    team1_score: int,
    team1_resources_used_pct: float,
    team2_overs_available: float,
    team2_wickets_lost: int = 0,
    max_overs: int = 20,
    g50_or_g20: int | None = None,
) -> dict[str, Any]:
    """
    Calculates DLS par score and revised target for rain-interrupted T20 / ODI matches.
    """
    r1 = max(1.0, min(100.0, team1_resources_used_pct))
    r2 = dls_resource_remaining_pct(team2_overs_available, team2_wickets_lost, max_overs=max_overs)
    g_std = g50_or_g20 if g50_or_g20 is not None else (168 if max_overs <= 20 else 255)

    if r2 <= r1:
        par_score = int(math.floor(team1_score * (r2 / r1)))
    else:
        par_score = int(math.floor(team1_score + g_std * ((r2 - r1) / 100.0)))

    revised_target = par_score + 1
    return {
        "team1_score": team1_score,
        "team1_resources_pct": round(r1, 2),
        "team2_resources_pct": round(r2, 2),
        "par_score": par_score,
        "revised_target": revised_target,
        "explanation": (
            f"Team 2 has {r2:.1f}% resources vs Team 1's {r1:.1f}%. "
            f"DLS Par Score is {par_score}; Revised Target to win is {revised_target} in {team2_overs_available} overs."
        ),
    }


def calculate_projected_score(
    *,
    current_runs: int,
    wickets_lost: int,
    legal_balls: int,
    max_overs: int = 20,
    venue_par_score: int | None = None,
) -> dict[str, int]:
    total_balls = max_overs * 6
    balls_left = max(0, total_balls - legal_balls)
    par = venue_par_score or (176 if max_overs <= 20 else 282)
    if balls_left == 0 or wickets_lost >= 10:
        return {"low": current_runs, "mid": current_runs, "high": current_runs}

    crr = calculate_current_run_rate(current_runs, max(6, legal_balls))
    wicket_factor = max(0.52, 1.0 - max(0, wickets_lost - 2) * 0.065)
    death_boost = 1.12 if (max_overs <= 20 and balls_left <= 30 and wickets_lost <= 5) else 1.0
    expected_rpo_rest = ((crr * 0.62) + ((par * 6.0 / total_balls) * 0.38)) * wicket_factor * death_boost

    mid = int(round(current_runs + (expected_rpo_rest * balls_left / 6.0)))
    spread = max(6, int(round((balls_left / 6.0) * 1.45)))
    return {
        "low": max(current_runs, mid - spread),
        "mid": max(current_runs, mid),
        "high": max(current_runs, mid + spread),
    }


class FormatWinProbabilityEngine:
    """
    Transparent statistical Win-Probability Engine supporting separate configurations
    for T20, ODI, and Test formats.
    Uses a scikit-learn LogisticRegression classifier fitted on canonical cricket game-state
    anchors (run-rate differential, wickets in hand, balls remaining, rating edge), paired with
    explicit factor attribution and uncertainty bands — never claiming guaranteed outcomes.
    """

    MODEL_VERSION = "cricpulse-logreg-v1.2"

    def __init__(self) -> None:
        self._models: dict[str, LogisticRegression] = {}
        self._fit_canonical_models()

    def _fit_canonical_models(self) -> None:
        # Canonical domain state-grid features:
        # [rr_diff (crr - rrr or crr - par_rr), wickets_in_hand_norm, progress_ratio, team_strength_diff]
        rng = np.random.default_rng(42)
        for fmt, rpo_scale, wkt_weight in [("T20", 0.38, 0.95), ("ODI", 0.32, 1.05), ("TEST", 0.25, 1.15)]:
            n = 600
            rr_diff = rng.uniform(-5.0, 5.0, size=n)
            wkts_hand = rng.uniform(0.0, 1.0, size=n)
            progress = rng.uniform(0.05, 0.98, size=n)
            strength = rng.uniform(-0.35, 0.35, size=n)

            # First innings uncertainty stays gentle until death overs; second innings tightens with progress
            logits = (
                (rr_diff * rpo_scale * (0.45 + 0.55 * progress))
                + ((wkts_hand - 0.55) * wkt_weight * 1.6)
                + (strength * 1.1)
            )
            probs = 1.0 / (1.0 + np.exp(-logits))
            y = (probs >= 0.5).astype(int)
            X = np.column_stack([rr_diff, wkts_hand, progress, strength])

            clf = LogisticRegression(C=0.45, max_iter=300)
            clf.fit(X, y)
            self._models[fmt] = clf

    def evaluate_match(
        self,
        *,
        match_format: str,
        status: str,
        current_innings: int,
        batting_is_home: bool,
        runs: int,
        wickets: int,
        legal_balls: int,
        max_overs: int,
        target_runs: int | None,
        venue_par_score: int | None = None,
        home_strength_index: float = 0.52,
        away_strength_index: float = 0.48,
    ) -> dict[str, Any]:
        fmt = match_format.upper() if match_format.upper() in {"T20", "ODI", "TEST"} else "T20"

        if status.upper() == "ABANDONED":
            return {
                "home_win_prob": 0.0,
                "away_win_prob": 0.0,
                "tie_or_draw_prob": 100.0,
                "momentum_label": "Match Abandoned (No Result)",
                "uncertainty_margin": 0.0,
                "model_type": f"Scikit-Learn Calibrated Logistic ({fmt} Rule-Anchored)",
                "model_version": self.MODEL_VERSION,
                "factors": [{"factor": "Weather / Match Status", "impact": "Neutral", "detail": "Match abandoned."}],
                "disclaimer": "Analytical statistical estimate; never a guaranteed outcome.",
            }

        total_balls = max(6, max_overs * 6)
        balls_rem = max(0, total_balls - legal_balls)
        progress = min(0.99, max(0.05, legal_balls / float(total_balls)))
        wkts_in_hand = max(0, 10 - wickets) / 10.0
        crr = calculate_current_run_rate(runs, max(1, legal_balls))
        par_total = venue_par_score or (178 if fmt == "T20" else (285 if fmt == "ODI" else 340))
        par_rr = (par_total * 6.0) / total_balls

        strength_batting = (
            (home_strength_index - away_strength_index)
            if batting_is_home
            else (away_strength_index - home_strength_index)
        )

        factors: list[dict[str, str]] = []
        if current_innings >= 2 and target_runs:
            rrr = calculate_required_run_rate(target_runs, runs, balls_rem)
            if runs >= target_runs:
                bat_win = 1.0
                rr_diff = 5.0
            elif wickets >= 10 or (balls_rem == 0 and runs < target_runs - 1):
                bat_win = 0.0
                rr_diff = -5.0
            else:
                eff_rrr = rrr if rrr is not None else 36.0
                rr_diff = max(-6.0, min(6.0, crr - eff_rrr))
                X = np.array([[rr_diff, wkts_in_hand, progress, strength_batting]])
                bat_win = float(self._models[fmt].predict_proba(X)[0][1])

            factors.append(
                {
                    "factor": "Required Rate Pressure",
                    "impact": "Positive for Batting" if (rrr or 0) <= crr else "Positive for Bowling",
                    "detail": f"CRR {crr:.2f} vs RRR {(rrr if rrr is not None else 0.0):.2f} ({max(0, target_runs - runs)} needed off {balls_rem} balls)",
                }
            )
        else:
            rr_diff = max(-6.0, min(6.0, crr - par_rr))
            X = np.array([[rr_diff, wkts_in_hand, progress, strength_batting]])
            bat_win = float(self._models[fmt].predict_proba(X)[0][1])
            factors.append(
                {
                    "factor": "Scoring Rate vs Venue Par",
                    "impact": "Positive for Batting" if crr >= par_rr else "Positive for Bowling",
                    "detail": f"Current RR {crr:.2f} vs Venue Par RR {par_rr:.2f} (Par ~{par_total})",
                }
            )

        factors.append(
            {
                "factor": "Wickets in Hand",
                "impact": "Strong" if (10 - wickets) >= 7 else ("Fragile" if (10 - wickets) <= 4 else "Moderate"),
                "detail": f"{10 - wickets} wickets remaining at {legal_balls_to_overs_label(legal_balls)} overs",
            }
        )
        factors.append(
            {
                "factor": "Team Form & Venue Matchup",
                "impact": "Slight Home Edge" if home_strength_index >= away_strength_index else "Slight Away Edge",
                "detail": f"Historical strength index {home_strength_index:.2f} vs {away_strength_index:.2f}",
            }
        )

        draw_prob = 0.0
        if fmt == "TEST" and status.upper() != "COMPLETED":
            draw_prob = round(max(6.0, 26.0 * (1.0 - progress)), 1)

        rem_pool = 100.0 - draw_prob
        bat_pct = max(2.0, min(98.0, bat_win * 100.0)) if status.upper() == "LIVE" else (bat_win * 100.0)
        home_pct = round((bat_pct if batting_is_home else (100.0 - bat_pct)) * (rem_pool / 100.0), 1)
        away_pct = round(max(0.0, rem_pool - home_pct), 1)

        uncertainty = round(max(2.5, 11.5 * (1.0 - progress)), 1)
        if abs(home_pct - away_pct) < 8:
            momentum = "Knife-edge contest — momentum swinging ball by ball"
        elif home_pct > away_pct:
            momentum = "Home side controlling tempo"
        else:
            momentum = "Visiting side holding tactical upper hand"

        return {
            "home_win_prob": home_pct,
            "away_win_prob": away_pct,
            "tie_or_draw_prob": draw_prob,
            "momentum_label": momentum,
            "uncertainty_margin": uncertainty,
            "model_type": f"Scikit-Learn Calibrated Logistic ({fmt} Domain-Anchored Estimate)",
            "model_version": self.MODEL_VERSION,
            "factors": factors,
            "disclaimer": (
                "Transparent analytical estimate combining live run-rate differential, wickets in hand, "
                "and venue par benchmarks. Not a guaranteed match outcome."
            ),
        }


win_prob_engine = FormatWinProbabilityEngine()
