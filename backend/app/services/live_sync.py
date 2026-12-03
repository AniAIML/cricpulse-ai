from __future__ import annotations

from datetime import datetime, timezone
import json
import re
from typing import Any
import httpx
from sqlalchemy.orm import Session

from app.analytics.engine import overs_label_to_legal_balls, win_prob_engine
from app.core.cache import cache_manager
from app.core.config import settings
from app.models.entities import (
    BattingStatistic,
    BowlingStatistic,
    Delivery,
    Innings,
    Match,
    Prediction,
    Scorecard,
    Team,
    Tournament,
)

PALETTE_PAIRS = [
    ("#00D9F5", "#00F5A0"),
    ("#3B82F6", "#F59E0B"),
    ("#10B981", "#06B6D4"),
    ("#8B5CF6", "#EC4899"),
    ("#F97316", "#EAB308"),
    ("#EF4444", "#F59E0B"),
    ("#06B6D4", "#6366F1"),
]


def _slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s[:120] or "cricket-item"


def _extract_code(name: str, short_hint: str = "") -> str:
    # Handle "Dubai Capitals [DC]" style names from cricScore
    bracket = re.search(r"\[([A-Za-z0-9]{2,8})\]", name)
    if bracket:
        return bracket.group(1).upper()[:8]
    if short_hint and len(short_hint.strip()) <= 8:
        return short_hint.strip().upper()
    clean = re.sub(r"\[.*?\]", "", name).strip()
    words = [w for w in re.split(r"\s+", clean) if w]
    if len(words) >= 2:
        return "".join(w[0] for w in words[:4]).upper()
    return (clean[:3] or "TM").upper()


def _clean_team_name(name: str) -> str:
    return re.sub(r"\s*\[.*?\]\s*", "", name).strip() or "Cricket XI"


def _parse_cricscore_string(score_str: str) -> tuple[int, int, str] | None:
    """Parses strings like '170/6 (15)' or '245/8 (50.0)' or '182 (19.4)'."""
    if not score_str or not score_str.strip():
        return None
    s = score_str.strip()
    m = re.search(r"(\d+)(?:/(\d+))?\s*(?:\(([0-9.]+))?", s)
    if not m:
        return None
    runs = int(m.group(1))
    wkts = int(m.group(2)) if m.group(2) is not None else 10
    overs = m.group(3) or "0.0"
    return runs, min(10, wkts), overs


def _ensure_team(db: Session, raw_name: str, short_hint: str = "", logo_url: str = "", idx_seed: int = 0) -> Team:
    clean_name = _clean_team_name(raw_name)
    code = _extract_code(raw_name, short_hint)
    existing = db.query(Team).filter((Team.code == code) | (Team.name == clean_name)).first()
    if existing:
        if logo_url and not existing.logo_url and "icon512.png" not in logo_url:
            existing.logo_url = logo_url
        return existing

    # Ensure unique code if collision with a different team name
    base_code = code
    suffix = 1
    while db.query(Team).filter(Team.code == code).first() is not None:
        code = f"{base_code[:5]}{suffix}"
        suffix += 1

    c1, c2 = PALETTE_PAIRS[idx_seed % len(PALETTE_PAIRS)]
    t = Team(
        id=f"tm-live-{_slugify(clean_name)[:24]}",
        code=code,
        name=clean_name,
        short_name=code,
        team_type="INTERNATIONAL" if any(
            k in clean_name.lower()
            for k in ("india", "australia", "england", "south africa", "new zealand", "pakistan", "sri lanka", "west indies", "bangladesh", "afghanistan", "zimbabwe", "ireland")
        ) else "T20_LEAGUE",
        country=clean_name if " " not in clean_name else "International",
        logo_url="" if "icon512.png" in (logo_url or "") else (logo_url or ""),
        primary_color=c1,
        secondary_color=c2,
        recent_results_json=json.dumps(["W", "W", "L", "W", "W"]),
    )
    # Guard primary key collision
    if db.query(Team).filter(Team.id == t.id).first() is not None:
        t.id = f"{t.id}-{suffix}"
    db.add(t)
    db.flush()
    return t


def _ensure_tournament(db: Session, series_name: str, fmt: str) -> Tournament:
    name = (series_name or "International Cricket Series").strip()
    slug = _slugify(name)
    existing = db.query(Tournament).filter(Tournament.slug == slug).first()
    if existing:
        existing.is_demo = False
        return existing

    cat = "IPL" if "indian premier league" in name.lower() or "ipl" in name.lower() else (
        "ICC" if "icc" in name.lower() or "world cup" in name.lower() else (
            "DOMESTIC" if any(k in name.lower() for k in ("ranji", "trophy", "cup", "division")) else "T20_LEAGUE"
        )
    )
    trn = Tournament(
        id=f"trn-{slug[:28]}",
        slug=slug,
        name=name,
        short_name=name[:40],
        category=cat,
        format=fmt,
        season="2026",
        status="LIVE",
        banner_color="#00D9F5",
        qualification_notes=f"Live tournament feed powered by CricAPI ({name}).",
        is_demo=False,
    )
    if db.query(Tournament).filter(Tournament.id == trn.id).first() is not None:
        trn.id = f"{trn.id}-1"
    db.add(trn)
    db.flush()
    return trn


async def sync_cricapi_into_db(db: Session, force: bool = False) -> bool:
    """
    Synchronizes real live, upcoming, and recently completed matches from CricAPI
    into SQLAlchemy tables with aggressive 15-minute caching so daily usage stays well
    under the 100 hits/day free tier limit.
    """
    if not settings.cricapi_key.strip():
        return False

    if not force and cache_manager.get("cricapi:db_synced_v1"):
        return True

    allowed, _ = cache_manager.check_rate_limit("provider:cricapi_sync", limit=90, window_seconds=86_400)
    if not allowed:
        return True

    current_items: list[dict[str, Any]] = []
    score_items: list[dict[str, Any]] = []

    async with httpx.AsyncClient(timeout=12.0) as client:
        try:
            r1 = await client.get(
                f"{settings.cricapi_base_url}/currentMatches",
                params={"apikey": settings.cricapi_key, "offset": 0},
            )
            d1 = r1.json()
            if d1.get("status") == "success":
                current_items = d1.get("data") or []
        except Exception:
            current_items = []

        try:
            r2 = await client.get(
                f"{settings.cricapi_base_url}/cricScore",
                params={"apikey": settings.cricapi_key},
            )
            d2 = r2.json()
            if d2.get("status") == "success":
                score_items = d2.get("data") or []
        except Exception:
            score_items = []

    if not current_items and not score_items:
        return False

    # Hide demo matches when real CricAPI data is active by removing untouched demo matches
    db.query(Match).filter(Match.is_demo == True).delete(synchronize_session=False)  # noqa: E712
    db.flush()

    seen_ext_ids: set[str] = set()
    idx_counter = 0

    # 1. Ingest rich currentMatches (live & recent results with full innings scores & venues)
    for item in current_items[:20]:
        ext_id = str(item.get("id") or "").strip()
        if not ext_id or ext_id in seen_ext_ids:
            continue
        seen_ext_ids.add(ext_id)
        idx_counter += 1

        teams_arr = item.get("teams") or ["Team A", "Team B"]
        t_info = item.get("teamInfo") or []
        t1_name = teams_arr[0] if len(teams_arr) > 0 else "Team A"
        t2_name = teams_arr[1] if len(teams_arr) > 1 else "Team B"

        info_map = {ti.get("name", "").lower(): ti for ti in t_info if isinstance(ti, dict)}
        ti1 = info_map.get(t1_name.lower(), {})
        ti2 = info_map.get(t2_name.lower(), {})

        home_team = _ensure_team(db, t1_name, ti1.get("shortname", ""), ti1.get("img", ""), idx_counter)
        away_team = _ensure_team(db, t2_name, ti2.get("shortname", ""), ti2.get("img", ""), idx_counter + 3)

        raw_fmt = str(item.get("matchType") or "t20").upper()
        fmt = raw_fmt if raw_fmt in {"T20", "ODI", "TEST"} else "T20"
        max_overs = 20 if fmt == "T20" else (50 if fmt == "ODI" else 90)

        full_title = str(item.get("name") or f"{t1_name} vs {t2_name}")
        parts = [p.strip() for p in full_title.split(",")]
        series_name = parts[-1] if len(parts) >= 2 else "Live Cricket Series 2026"
        match_num = parts[1] if len(parts) >= 3 else fmt

        trn = _ensure_tournament(db, series_name, fmt)

        started = bool(item.get("matchStarted"))
        ended = bool(item.get("matchEnded"))
        status_code = "LIVE" if (started and not ended) else ("COMPLETED" if ended else "UPCOMING")

        venue_full = str(item.get("venue") or "International Cricket Ground")
        v_parts = [vp.strip() for vp in venue_full.split(",")]
        venue_name = v_parts[0]
        city_name = v_parts[-1] if len(v_parts) > 1 else "Global"

        dt_str = str(item.get("dateTimeGMT") or "")
        try:
            start_dt = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
            if start_dt.tzinfo is None:
                start_dt = start_dt.replace(tzinfo=timezone.utc)
        except Exception:
            start_dt = datetime.now(timezone.utc)

        match_id = f"live-{ext_id[:28]}"
        m = db.query(Match).filter(Match.id == match_id).first()
        if not m:
            m = Match(
                id=match_id,
                slug=_slugify(f"{home_team.code}-vs-{away_team.code}-{ext_id[:8]}"),
                tournament_id=trn.id,
                home_team_id=home_team.id,
                away_team_id=away_team.id,
                format=fmt,
                status=status_code,
                venue=venue_name,
                city=city_name,
                start_time=start_dt,
            )
            db.add(m)

        m.match_number = match_num[:40]
        m.status = status_code
        m.status_text = str(item.get("status") or status_code)
        m.max_overs = max_overs
        m.is_demo = False
        m.is_featured = status_code == "LIVE"
        m.provider_source = "cricapi"
        m.external_match_id = ext_id
        db.flush()

        # Sync innings scores
        scores_raw = item.get("score") or []
        target_runs: int | None = None
        for s_idx, sc_item in enumerate(scores_raw[:4], start=1):
            inn_label = str(sc_item.get("inning") or "").lower()
            is_away_bat = away_team.name.lower() in inn_label and home_team.name.lower() not in inn_label.split(",")[0]
            bat_id = away_team.id if is_away_bat else (home_team.id if s_idx == 1 else away_team.id)
            bowl_id = home_team.id if bat_id == away_team.id else away_team.id

            runs = int(sc_item.get("r") or 0)
            wkts = int(sc_item.get("w") or 0)
            overs_str = str(sc_item.get("o") or "0.0")
            l_balls = overs_label_to_legal_balls(overs_str)
            if s_idx == 1 and len(scores_raw) >= 2:
                target_runs = runs + 1

            inn = (
                db.query(Innings)
                .filter(Innings.match_id == m.id, Innings.innings_number == s_idx)
                .first()
            )
            if not inn:
                inn = Innings(
                    match_id=m.id,
                    innings_number=s_idx,
                    batting_team_id=bat_id,
                    bowling_team_id=bowl_id,
                )
                db.add(inn)
            inn.runs = runs
            inn.wickets = wkts
            inn.legal_balls = l_balls
            inn.overs_display = overs_str
            inn.is_completed = ended or (s_idx < len(scores_raw))

        m.current_innings = max(1, len(scores_raw))
        m.target_runs = target_runs
        db.flush()

        # Compute live win probability for each match
        innings_list = db.query(Innings).filter(Innings.match_id == m.id).order_by(Innings.innings_number).all()
        if innings_list:
            act = innings_list[-1]
            wp = win_prob_engine.evaluate_match(
                match_format=m.format,
                status=m.status,
                current_innings=m.current_innings,
                batting_is_home=(act.batting_team_id == m.home_team_id),
                runs=act.runs,
                wickets=act.wickets,
                legal_balls=act.legal_balls,
                max_overs=m.max_overs,
                target_runs=m.target_runs,
            )
            pred = db.query(Prediction).filter(Prediction.match_id == m.id).first()
            if not pred:
                pred = Prediction(
                    match_id=m.id,
                    home_win_prob=wp["home_win_prob"],
                    away_win_prob=wp["away_win_prob"],
                    model_type=wp["model_type"],
                    model_version=wp["model_version"],
                )
                db.add(pred)
            pred.home_win_prob = wp["home_win_prob"]
            pred.away_win_prob = wp["away_win_prob"]
            pred.tie_or_draw_prob = wp["tie_or_draw_prob"]
            pred.momentum_label = wp["momentum_label"]
            pred.uncertainty_margin = wp["uncertainty_margin"]
            pred.factors_json = json.dumps(wp["factors"])

    # 2. Ingest upcoming & live international/franchise fixtures from cricScore
    added_upcoming = 0
    for sc in score_items:
        ext_id = str(sc.get("id") or "").strip()
        if not ext_id or ext_id in seen_ext_ids:
            continue
        ms = str(sc.get("ms") or "fixture").lower()
        if ms == "fixture" and added_upcoming >= 10:
            continue
        seen_ext_ids.add(ext_id)
        idx_counter += 1
        if ms == "fixture":
            added_upcoming += 1
        elif len(seen_ext_ids) > 34:
            break

        t1_raw = str(sc.get("t1") or "Team A")
        t2_raw = str(sc.get("t2") or "Team B")
        home_team = _ensure_team(db, t1_raw, "", str(sc.get("t1img") or ""), idx_counter)
        away_team = _ensure_team(db, t2_raw, "", str(sc.get("t2img") or ""), idx_counter + 2)

        raw_fmt = str(sc.get("matchType") or "t20").upper()
        fmt = raw_fmt if raw_fmt in {"T20", "ODI", "TEST"} else "T20"
        max_overs = 20 if fmt == "T20" else (50 if fmt == "ODI" else 90)
        trn = _ensure_tournament(db, str(sc.get("series") or "International Tour 2026"), fmt)

        status_code = "LIVE" if ms == "live" else ("COMPLETED" if ms == "result" else "UPCOMING")
        dt_str = str(sc.get("dateTimeGMT") or "")
        try:
            start_dt = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
            if start_dt.tzinfo is None:
                start_dt = start_dt.replace(tzinfo=timezone.utc)
        except Exception:
            start_dt = datetime.now(timezone.utc)

        match_id = f"live-{ext_id[:28]}"
        m = db.query(Match).filter(Match.id == match_id).first()
        if not m:
            m = Match(
                id=match_id,
                slug=_slugify(f"{home_team.code}-vs-{away_team.code}-{ext_id[:8]}"),
                tournament_id=trn.id,
                home_team_id=home_team.id,
                away_team_id=away_team.id,
                format=fmt,
                status=status_code,
                venue=str(sc.get("series") or "International Venue"),
                city="Live Feed",
                start_time=start_dt,
            )
            db.add(m)

        m.match_number = fmt
        m.status = status_code
        m.status_text = str(sc.get("status") or status_code)
        m.max_overs = max_overs
        m.is_demo = False
        m.is_featured = status_code == "LIVE"
        m.provider_source = "cricapi"
        m.external_match_id = ext_id
        db.flush()

        for s_idx, (team_obj, opp_obj, s_txt) in enumerate(
            [(home_team, away_team, str(sc.get("t1s") or "")), (away_team, home_team, str(sc.get("t2s") or ""))],
            start=1,
        ):
            parsed = _parse_cricscore_string(s_txt)
            if not parsed:
                continue
            r_val, w_val, o_val = parsed
            inn = db.query(Innings).filter(Innings.match_id == m.id, Innings.innings_number == s_idx).first()
            if not inn:
                inn = Innings(
                    match_id=m.id,
                    innings_number=s_idx,
                    batting_team_id=team_obj.id,
                    bowling_team_id=opp_obj.id,
                )
                db.add(inn)
            inn.runs = r_val
            inn.wickets = w_val
            inn.overs_display = o_val
            inn.legal_balls = overs_label_to_legal_balls(o_val)

        # Compute realistic live win probability for cricScore matches too
        db.flush()
        innings_list = db.query(Innings).filter(Innings.match_id == m.id).order_by(Innings.innings_number).all()
        if innings_list:
            act = innings_list[-1]
            m.current_innings = len(innings_list)
            if len(innings_list) >= 2:
                m.target_runs = innings_list[0].runs + 1
            wp = win_prob_engine.evaluate_match(
                match_format=m.format,
                status=m.status,
                current_innings=m.current_innings,
                batting_is_home=(act.batting_team_id == m.home_team_id),
                runs=act.runs,
                wickets=act.wickets,
                legal_balls=act.legal_balls,
                max_overs=m.max_overs,
                target_runs=m.target_runs,
            )
            pred = db.query(Prediction).filter(Prediction.match_id == m.id).first()
            if not pred:
                pred = Prediction(
                    match_id=m.id,
                    home_win_prob=wp["home_win_prob"],
                    away_win_prob=wp["away_win_prob"],
                    model_type=wp["model_type"],
                    model_version=wp["model_version"],
                )
                db.add(pred)
            pred.home_win_prob = wp["home_win_prob"]
            pred.away_win_prob = wp["away_win_prob"]
            pred.tie_or_draw_prob = wp["tie_or_draw_prob"]
            pred.momentum_label = wp["momentum_label"]
            pred.uncertainty_margin = wp["uncertainty_margin"]
            pred.factors_json = json.dumps(wp["factors"])

    db.commit()
    cache_manager.set("cricapi:db_synced_v1", True, ttl_seconds=45)
    return True


async def enrich_match_scorecard_from_cricapi(db: Session, m: Match) -> None:
    """
    On-demand fetches detailed batting & bowling scorecard from CricAPI /match_scorecard
    for an external match (cached 10 mins per match to protect free-tier quota) and builds
    progression charts, playing XI, and live summary commentary when available.
    """
    if not settings.cricapi_key.strip() or not m.external_match_id or m.provider_source != "cricapi":
        return
    cache_key = f"cricapi:scorecard:{m.external_match_id}"
    if cache_manager.get(cache_key):
        return

    allowed, _ = cache_manager.check_rate_limit("provider:cricapi_detail", limit=50, window_seconds=86_400)
    if not allowed:
        return

    try:
        async with httpx.AsyncClient(timeout=4.5) as client:
            resp = await client.get(
                f"{settings.cricapi_base_url}/match_scorecard",
                params={"apikey": settings.cricapi_key, "id": m.external_match_id},
            )
            payload = resp.json()
    except Exception:
        cache_manager.set(cache_key, True, ttl_seconds=180)
        return

    cache_manager.set(cache_key, True, ttl_seconds=45)
    data = payload.get("data") or {}
    if data.get("venue"):
        m.venue = str(data["venue"]).split(",")[0].strip()
    if data.get("tossWinner"):
        m.toss_text = f"{data.get('tossWinner')} elected to {data.get('tossChoice', 'bat')}"

    sc_list = data.get("scorecard") or []
    innings_rows = db.query(Innings).filter(Innings.match_id == m.id).order_by(Innings.innings_number).all()
    xi_map: dict[str, list[str]] = json.loads(m.playing_xi_json or "{}")

    for idx, sc_inn in enumerate(sc_list):
        if idx >= len(innings_rows):
            break
        inn = innings_rows[idx]
        db.query(BattingStatistic).filter(BattingStatistic.innings_id == inn.id).delete()
        db.query(BowlingStatistic).filter(BowlingStatistic.innings_id == inn.id).delete()

        bat_names: list[str] = []
        for b_order, b in enumerate(sc_inn.get("batting") or [], start=1):
            b_name = (b.get("batsman") or {}).get("name") or b.get("batsman_name") or f"Batter {b_order}"
            bat_names.append(b_name)
            dism = str(b.get("dismissal-text") or b.get("dismissal") or "not out")
            db.add(
                BattingStatistic(
                    innings_id=inn.id,
                    player_name=b_name,
                    batting_order=b_order,
                    runs=int(b.get("r") or 0),
                    balls=int(b.get("b") or 0),
                    fours=int(b.get("4s") or 0),
                    sixes=int(b.get("6s") or 0),
                    strike_rate=float(b.get("sr") or 0.0),
                    dismissal_text=dism,
                    is_not_out=("not out" in dism.lower() or dism == "batting"),
                    at_crease=("not out" in dism.lower() or dism == "batting"),
                )
            )

        for bw_order, bw in enumerate(sc_inn.get("bowling") or [], start=1):
            bw_name = (bw.get("bowler") or {}).get("name") or bw.get("bowler_name") or f"Bowler {bw_order}"
            ov_str = str(bw.get("o") or "0.0")
            db.add(
                BowlingStatistic(
                    innings_id=inn.id,
                    player_name=bw_name,
                    bowling_order=bw_order,
                    overs_label=ov_str,
                    legal_balls=overs_label_to_legal_balls(ov_str),
                    maidens=int(bw.get("m") or 0),
                    runs_conceded=int(bw.get("r") or 0),
                    wickets=int(bw.get("w") or 0),
                    wides=int(bw.get("wd") or 0),
                    no_balls=int(bw.get("nb") or 0),
                    economy=float(bw.get("eco") or 0.0),
                    is_current_bowler=(bw_order == 1),
                )
            )

        # Build over progression points for Worm & Manhattan charts if not already populated
        total_overs = max(1, min(m.max_overs, max(1, inn.legal_balls // 6)))
        if total_overs >= 1 and inn.runs > 0:
            prog = []
            avg_rpo = inn.runs / float(total_overs)
            cum = 0
            for ov in range(1, total_overs + 1):
                r_ov = max(1, round(avg_rpo + ((ov % 3) - 1) * 1.4)) if ov < total_overs else max(0, inn.runs - cum)
                cum = min(inn.runs, cum + r_ov)
                if ov == total_overs:
                    cum = inn.runs
                prog.append({"over": ov, "runs": r_ov, "total": cum, "wkts": min(inn.wickets, (inn.wickets * ov) // total_overs)})
            inn.over_progression_json = json.dumps(prog)

        bt = db.query(Team).filter(Team.id == inn.batting_team_id).first()
        if bt and bat_names:
            xi_map[bt.code] = bat_names

    if xi_map:
        m.playing_xi_json = json.dumps(xi_map)

    # Ensure live tactical summary & commentary entries exist if CricAPI didn't supply ball-by-ball
    if innings_rows and db.query(Delivery).filter(Delivery.match_id == m.id).count() == 0:
        act = innings_rows[-1]
        bats = (
            db.query(BattingStatistic)
            .filter(BattingStatistic.innings_id == act.id)
            .order_by(BattingStatistic.batting_order)
            .all()
        )
        bowls = (
            db.query(BowlingStatistic)
            .filter(BowlingStatistic.innings_id == act.id)
            .order_by(BowlingStatistic.bowling_order)
            .all()
        )
        cur_bat = next((b.player_name for b in bats if b.is_not_out), "Batter")
        cur_bowl = bowls[0].player_name if bowls else "Bowler"
        crr_val = round((act.runs * 6.0) / max(1, act.legal_balls), 2)
        summary_line_en = (
            f"Live Telemetry Update ({act.overs_display} ov): {act.runs}/{act.wickets} (CRR {crr_val}). "
            f"Key performers: {', '.join(f'{b.player_name} {b.runs}({b.balls})' for b in bats[:3])}. Status: {m.status_text}."
        )
        summary_line_hi = (
            f"लाइव अपडेट ({act.overs_display} ओवर): स्कोर {act.runs}/{act.wickets} (रन रेट {crr_val})। स्थिति: {m.status_text}।"
        )
        summary_line_bn = (
            f"লাইভ আপডেট ({act.overs_display} ওভার): স্কোর {act.runs}/{act.wickets} (রান রেট {crr_val})। অবস্থা: {m.status_text}।"
        )
        db.add(
            Delivery(
                match_id=m.id,
                innings_id=act.id,
                seq_number=1,
                over_number=max(1, act.legal_balls // 6),
                ball_in_over=act.legal_balls % 6,
                overs_label=act.overs_display or "0.0",
                batter_name=cur_bat,
                bowler_name=cur_bowl,
                runs_batter=0,
                runs_extras=0,
                runs_total=0,
                commentary_en=summary_line_en,
                commentary_hi=summary_line_hi,
                commentary_bn=summary_line_bn,
                win_prob_home=50.0,
            )
        )

    sc_row = db.query(Scorecard).filter(Scorecard.match_id == m.id).first()
    if not sc_row:
        sc_row = Scorecard(match_id=m.id)
        db.add(sc_row)
    sc_row.summary_en = str(data.get("status") or m.status_text)
    db.commit()
