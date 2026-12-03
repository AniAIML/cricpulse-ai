from __future__ import annotations

import json
from typing import Any
from sqlalchemy.orm import Session

from app.analytics.engine import (
    calculate_current_run_rate,
    calculate_projected_score,
    calculate_required_run_rate,
    win_prob_engine,
)
from app.models.entities import (
    BattingStatistic,
    BowlingStatistic,
    Delivery,
    Innings,
    Match,
    Player,
    PlayerStatistic,
    Prediction,
    Scorecard,
    Team,
    Tournament,
)


def serialize_team_mini(t: Team | None) -> dict[str, Any]:
    if not t:
        return {"id": "", "code": "TBA", "name": "TBA", "short_name": "TBA", "logo_url": "", "primary_color": "#00D9F5", "secondary_color": "#00F5A0"}
    return {
        "id": t.id,
        "code": t.code,
        "name": t.name,
        "short_name": t.short_name,
        "team_type": t.team_type,
        "country": t.country,
        "logo_url": t.logo_url or "",
        "primary_color": t.primary_color,
        "secondary_color": t.secondary_color,
    }


def serialize_match_card(db: Session, m: Match) -> dict[str, Any]:
    home = db.query(Team).filter(Team.id == m.home_team_id).first()
    away = db.query(Team).filter(Team.id == m.away_team_id).first()
    trn = db.query(Tournament).filter(Tournament.id == m.tournament_id).first()
    innings_rows = db.query(Innings).filter(Innings.match_id == m.id).order_by(Innings.innings_number).all()
    pred = db.query(Prediction).filter(Prediction.match_id == m.id).first()

    home_inn = next((i for i in reversed(innings_rows) if i.batting_team_id == m.home_team_id), None)
    away_inn = next((i for i in reversed(innings_rows) if i.batting_team_id == m.away_team_id), None)

    active_inn = innings_rows[-1] if innings_rows else None
    crr = calculate_current_run_rate(active_inn.runs, active_inn.legal_balls) if active_inn else 0.0
    balls_rem = max(0, m.max_overs * 6 - (active_inn.legal_balls if active_inn else 0))
    rrr = (
        calculate_required_run_rate(m.target_runs, active_inn.runs, balls_rem)
        if (m.target_runs and active_inn)
        else None
    )

    return {
        "id": m.id,
        "slug": m.slug,
        "match_number": m.match_number,
        "format": m.format,
        "status": m.status,
        "status_text": m.status_text,
        "venue": m.venue,
        "city": m.city,
        "start_time": m.start_time.isoformat() if m.start_time else None,
        "toss_text": m.toss_text,
        "current_innings": m.current_innings,
        "target_runs": m.target_runs,
        "max_overs": m.max_overs,
        "crr": crr,
        "rrr": rrr,
        "home_win_prob": pred.home_win_prob if pred else 50.0,
        "away_win_prob": pred.away_win_prob if pred else 50.0,
        "momentum_label": pred.momentum_label if pred else "Balanced contest",
        "is_featured": m.is_featured,
        "is_demo": m.is_demo,
        "provider_source": m.provider_source,
        "tournament": {
            "id": trn.id if trn else "",
            "slug": trn.slug if trn else "",
            "name": trn.name if trn else "",
            "short_name": trn.short_name if trn else "",
            "category": trn.category if trn else "",
        },
        "home_team": {
            **serialize_team_mini(home),
            "score": f"{home_inn.runs}/{home_inn.wickets}" if home_inn else "Yet to bat",
            "overs": home_inn.overs_display if home_inn else "-",
            "runs": home_inn.runs if home_inn else None,
            "wickets": home_inn.wickets if home_inn else None,
        },
        "away_team": {
            **serialize_team_mini(away),
            "score": f"{away_inn.runs}/{away_inn.wickets}" if away_inn else "Yet to bat",
            "overs": away_inn.overs_display if away_inn else "-",
            "runs": away_inn.runs if away_inn else None,
            "wickets": away_inn.wickets if away_inn else None,
        },
    }


def serialize_match_detail(db: Session, m: Match) -> dict[str, Any]:
    base = serialize_match_card(db, m)
    innings_rows = db.query(Innings).filter(Innings.match_id == m.id).order_by(Innings.innings_number).all()
    active_inn = innings_rows[-1] if innings_rows else None

    batters_at_crease = []
    current_bowler = None
    if active_inn:
        b_rows = (
            db.query(BattingStatistic)
            .filter(BattingStatistic.innings_id == active_inn.id, BattingStatistic.at_crease == True)  # noqa: E712
            .order_by(BattingStatistic.batting_order)
            .all()
        )
        batters_at_crease = [
            {
                "player_id": b.player_id,
                "name": b.player_name,
                "runs": b.runs,
                "balls": b.balls,
                "fours": b.fours,
                "sixes": b.sixes,
                "strike_rate": b.strike_rate,
                "on_strike": b.is_on_strike,
            }
            for b in b_rows
        ]
        bw = (
            db.query(BowlingStatistic)
            .filter(BowlingStatistic.innings_id == active_inn.id, BowlingStatistic.is_current_bowler == True)  # noqa: E712
            .first()
        )
        if bw:
            current_bowler = {
                "player_id": bw.player_id,
                "name": bw.player_name,
                "overs": bw.overs_label,
                "maidens": bw.maidens,
                "runs_conceded": bw.runs_conceded,
                "wickets": bw.wickets,
                "economy": bw.economy,
            }

    sc = db.query(Scorecard).filter(Scorecard.match_id == m.id).first()
    return {
        **base,
        "pitch_report": m.pitch_report,
        "weather_summary": m.weather_summary,
        "umpires": m.umpires,
        "referee": m.referee,
        "dls_applied": m.dls_applied,
        "dls_revised_target": m.dls_revised_target,
        "is_super_over": m.is_super_over,
        "playing_xi": json.loads(m.playing_xi_json or "{}"),
        "venue_stats": json.loads(m.venue_stats_json or "{}"),
        "h2h_summary": json.loads(m.h2h_summary_json or "{}"),
        "batters_at_crease": batters_at_crease,
        "current_bowler": current_bowler,
        "editorial_summary": {
            "en": sc.summary_en if sc else "",
            "hi": sc.summary_hi if sc else "",
            "bn": sc.summary_bn if sc else "",
            "player_of_the_match": sc.player_of_the_match if sc else "",
            "key_moments": json.loads(sc.key_moments_json or "[]") if sc else [],
        },
    }


def serialize_scorecard(db: Session, m: Match) -> dict[str, Any]:
    innings_rows = db.query(Innings).filter(Innings.match_id == m.id).order_by(Innings.innings_number).all()
    teams_map = {t.id: t for t in db.query(Team).filter(Team.id.in_([m.home_team_id, m.away_team_id])).all()}
    out_innings = []
    for inn in innings_rows:
        bat_rows = (
            db.query(BattingStatistic)
            .filter(BattingStatistic.innings_id == inn.id)
            .order_by(BattingStatistic.batting_order)
            .all()
        )
        bowl_rows = (
            db.query(BowlingStatistic)
            .filter(BowlingStatistic.innings_id == inn.id)
            .order_by(BowlingStatistic.bowling_order)
            .all()
        )
        bt = teams_map.get(inn.batting_team_id)
        out_innings.append(
            {
                "innings_number": inn.innings_number,
                "team_code": bt.code if bt else "TEAM",
                "team_name": bt.name if bt else "Team",
                "runs": inn.runs,
                "wickets": inn.wickets,
                "overs": inn.overs_display,
                "run_rate": calculate_current_run_rate(inn.runs, inn.legal_balls),
                "extras": {
                    "total": inn.extras_total,
                    "wides": inn.wides,
                    "no_balls": inn.no_balls,
                    "byes": inn.byes,
                    "leg_byes": inn.leg_byes,
                    "penalties": inn.penalties,
                },
                "batting": [
                    {
                        "player_id": b.player_id,
                        "name": b.player_name,
                        "runs": b.runs,
                        "balls": b.balls,
                        "fours": b.fours,
                        "sixes": b.sixes,
                        "strike_rate": b.strike_rate,
                        "dismissal": b.dismissal_text,
                        "is_not_out": b.is_not_out,
                        "at_crease": b.at_crease,
                    }
                    for b in bat_rows
                ],
                "bowling": [
                    {
                        "player_id": bw.player_id,
                        "name": bw.player_name,
                        "overs": bw.overs_label,
                        "maidens": bw.maidens,
                        "runs_conceded": bw.runs_conceded,
                        "wickets": bw.wickets,
                        "wides": bw.wides,
                        "no_balls": bw.no_balls,
                        "economy": bw.economy,
                    }
                    for bw in bowl_rows
                ],
                "fall_of_wickets": json.loads(inn.fow_json or "[]"),
                "partnerships": json.loads(inn.partnerships_json or "[]"),
            }
        )
    return {"match_id": m.id, "is_demo": m.is_demo, "innings": out_innings}


def serialize_match_analytics(db: Session, m: Match) -> dict[str, Any]:
    innings_rows = db.query(Innings).filter(Innings.match_id == m.id).order_by(Innings.innings_number).all()
    teams_map = {t.id: t for t in db.query(Team).filter(Team.id.in_([m.home_team_id, m.away_team_id])).all()}
    active_inn = innings_rows[-1] if innings_rows else None

    crr = calculate_current_run_rate(active_inn.runs, active_inn.legal_balls) if active_inn else 0.0
    balls_rem = max(0, m.max_overs * 6 - (active_inn.legal_balls if active_inn else 0))
    rrr = (
        calculate_required_run_rate(m.target_runs, active_inn.runs, balls_rem)
        if (m.target_runs and active_inn)
        else None
    )
    venue_stats = json.loads(m.venue_stats_json or "{}")
    projected = (
        calculate_projected_score(
            current_runs=active_inn.runs,
            wickets_lost=active_inn.wickets,
            legal_balls=active_inn.legal_balls,
            max_overs=m.max_overs,
            venue_par_score=venue_stats.get("avg_1st_innings"),
        )
        if active_inn
        else {"low": 0, "mid": 0, "high": 0}
    )

    pred = db.query(Prediction).filter(Prediction.match_id == m.id).first()
    if pred:
        wp_payload = {
            "home_win_prob": pred.home_win_prob,
            "away_win_prob": pred.away_win_prob,
            "tie_or_draw_prob": pred.tie_or_draw_prob,
            "momentum_label": pred.momentum_label,
            "uncertainty_margin": pred.uncertainty_margin,
            "model_type": pred.model_type,
            "model_version": pred.model_version,
            "factors": json.loads(pred.factors_json or "[]"),
            "disclaimer": pred.disclaimer,
        }
    elif active_inn:
        wp_payload = win_prob_engine.evaluate_match(
            match_format=m.format,
            status=m.status,
            current_innings=m.current_innings,
            batting_is_home=(active_inn.batting_team_id == m.home_team_id),
            runs=active_inn.runs,
            wickets=active_inn.wickets,
            legal_balls=active_inn.legal_balls,
            max_overs=m.max_overs,
            target_runs=m.target_runs,
        )
    else:
        wp_payload = {
            "home_win_prob": 50.0,
            "away_win_prob": 50.0,
            "tie_or_draw_prob": 0.0,
            "momentum_label": "Pre-match equilibrium",
            "uncertainty_margin": 11.0,
            "model_type": f"Scikit-Learn Calibrated Logistic ({m.format})",
            "model_version": win_prob_engine.MODEL_VERSION,
            "factors": [],
            "disclaimer": "Analytical statistical estimate; not a guaranteed outcome.",
        }

    progression_series: dict[int, dict[str, Any]] = {}
    for inn in innings_rows:
        t_code = teams_map.get(inn.batting_team_id).code if inn.batting_team_id in teams_map else f"INN{inn.innings_number}"
        for pt in json.loads(inn.over_progression_json or "[]"):
            ov = int(pt["over"])
            row = progression_series.setdefault(ov, {"over": ov})
            row[f"{t_code}_runs"] = pt["runs"]
            row[f"{t_code}_total"] = pt["total"]
            row[f"{t_code}_rr"] = round(pt["total"] / ov, 2)
            row[f"{t_code}_wkts"] = pt["wkts"]

    return {
        "match_id": m.id,
        "is_demo": m.is_demo,
        "crr": crr,
        "rrr": rrr,
        "balls_remaining": balls_rem,
        "projected_score": projected,
        "win_probability": wp_payload,
        "venue_stats": venue_stats,
        "h2h_summary": json.loads(m.h2h_summary_json or "{}"),
        "over_comparison": [progression_series[k] for k in sorted(progression_series.keys())],
    }


def serialize_player_full(db: Session, p: Player) -> dict[str, Any]:
    stats = db.query(PlayerStatistic).filter(PlayerStatistic.player_id == p.id).all()
    team = db.query(Team).filter(Team.id == p.team_id).first() if p.team_id else None
    ipl_team = db.query(Team).filter(Team.id == p.ipl_team_id).first() if p.ipl_team_id else None
    return {
        "id": p.id,
        "slug": p.slug,
        "full_name": p.full_name,
        "short_name": p.short_name,
        "country": p.country,
        "playing_role": p.playing_role,
        "batting_style": p.batting_style,
        "bowling_style": p.bowling_style,
        "jersey_number": p.jersey_number,
        "bio": p.bio,
        "team": serialize_team_mini(team) if team else None,
        "ipl_team": serialize_team_mini(ipl_team) if ipl_team else None,
        "career_records": json.loads(p.career_records_json or "[]"),
        "recent_performances": json.loads(p.recent_performances_json or "[]"),
        "statistics": [
            {
                "format": s.format,
                "matches": s.matches,
                "innings": s.innings_batted,
                "runs": s.runs,
                "highest_score": s.highest_score,
                "batting_average": s.batting_average,
                "strike_rate": s.strike_rate,
                "hundreds": s.hundreds,
                "fifties": s.fifties,
                "fours": s.fours,
                "sixes": s.sixes,
                "wickets": s.wickets,
                "best_bowling": s.best_bowling,
                "bowling_average": s.bowling_average,
                "economy": s.economy,
            }
            for s in stats
        ],
    }
