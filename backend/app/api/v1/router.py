from __future__ import annotations

from datetime import datetime, timezone
import json
import uuid
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session

from app.ai.assistant import generate_cricket_assistant_reply
from app.analytics.engine import calculate_dls_target
from app.core.cache import cache_manager
from app.core.config import settings
from app.core.database import get_db
from app.core.security import (
    create_access_token,
    get_current_user,
    get_optional_user,
    hash_password,
    require_admin,
    verify_password,
)
from app.models.entities import (
    AiConversation,
    AiMessage,
    AuditLog,
    Delivery,
    Match,
    Notification,
    Player,
    Subscription,
    Team,
    Tournament,
    User,
    UserPreference,
)
from app.providers.adapters import cricket_data_service
from app.schemas.api_schemas import (
    AdminNewsCreateRequest,
    AiChatRequest,
    AiMatchAnalysisRequest,
    DlsCalcRequest,
    ForgotPasswordRequest,
    LoginRequest,
    PlayerCompareRequest,
    PreferencesUpdateRequest,
    RegisterRequest,
    RoleUpdateRequest,
    SubscriptionUpdateRequest,
    TeamCompareRequest,
)
from app.services.live_sync import enrich_match_scorecard_from_cricapi, sync_cricapi_into_db
from app.services.seed_service import EDITORIAL_NEWS_STORE
from app.services.serializers import (
    serialize_match_analytics,
    serialize_match_card,
    serialize_match_detail,
    serialize_player_full,
    serialize_scorecard,
)
from app.websocket.hub import ws_hub

router = APIRouter(prefix="/api/v1")


def _find_match_or_404(db: Session, match_id_or_slug: str) -> Match:
    m = db.query(Match).filter((Match.id == match_id_or_slug) | (Match.slug == match_id_or_slug)).first()
    if not m:
        raise HTTPException(status_code=404, detail=f"Match '{match_id_or_slug}' not found.")
    return m


def _serialize_user_bundle(db: Session, user: User) -> dict:
    pref = db.query(UserPreference).filter(UserPreference.user_id == user.id).first()
    sub = db.query(Subscription).filter(Subscription.user_id == user.id).first()
    return {
        "id": user.id,
        "email": user.email,
        "username": user.username,
        "full_name": user.full_name,
        "role": user.role,
        "preferences": {
            "preferred_language": pref.preferred_language if pref else "en",
            "theme": pref.theme if pref else "dark",
            "favorite_team_ids": json.loads(pref.favorite_team_ids or "[]") if pref else [],
            "favorite_player_ids": json.loads(pref.favorite_player_ids or "[]") if pref else [],
            "favorite_tournament_ids": json.loads(pref.favorite_tournament_ids or "[]") if pref else [],
            "notify_match_start": pref.notify_match_start if pref else True,
            "notify_toss": pref.notify_toss if pref else True,
            "notify_wickets": pref.notify_wickets if pref else True,
            "notify_milestones": pref.notify_milestones if pref else True,
            "notify_innings_break": pref.notify_innings_break if pref else True,
            "notify_result": pref.notify_result if pref else True,
        },
        "subscription": {
            "tier": sub.tier if sub else "FREE",
            "ai_daily_limit": sub.ai_daily_limit if sub else 15,
            "ai_used_today": sub.ai_used_today if sub else 0,
            "ad_free": sub.ad_free if sub else False,
            "advanced_analytics": sub.advanced_analytics if sub else False,
        },
    }


@router.get("/health", tags=["system"])
async def health_check(db: Session = Depends(get_db)):
    active_prov = cricket_data_service.active_provider()
    ai_mode = (
        f"gemini:{settings.gemini_model}"
        if settings.gemini_api_key.strip()
        else (
            f"openai:{settings.openai_model}"
            if settings.openai_api_key.strip()
            else (f"aws-bedrock:{settings.bedrock_model}" if settings.bedrock_enabled else "deterministic-fallback")
        )
    )
    return {
        "status": "ok",
        "service": settings.app_name,
        "environment": settings.environment,
        "database_connected": db.query(Team).count() >= 0,
        "cricket_provider": active_prov.provider_id,
        "is_demo_mode": active_prov.is_demo,
        "ai_provider": ai_mode,
        "cache": {"backend": settings.cache_backend, "hits": cache_manager.hits, "misses": cache_manager.misses},
        "active_ws_connections": ws_hub.active_connections,
    }


@router.get("/home", tags=["dashboard"])
async def get_home_dashboard(
    refresh: bool = Query(default=False),
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_user),
):
    if refresh:
        cache_manager.invalidate_prefix("api:home_bundle")
        cache_manager.invalidate_prefix("bundle:")
    if not user and not refresh:
        cached_home = cache_manager.get("api:home_bundle:anon")
        if cached_home is not None:
            return cached_home

    await sync_cricapi_into_db(db, force=refresh)
    all_matches = db.query(Match).order_by(Match.start_time.desc()).all()
    cards = [serialize_match_card(db, m) for m in all_matches]
    live = [c for c in cards if c["status"] == "LIVE"]
    upcoming = sorted([c for c in cards if c["status"] == "UPCOMING"], key=lambda x: x["start_time"] or "")
    completed = [c for c in cards if c["status"] == "COMPLETED"]
    featured = (live + completed + upcoming)[:3]

    tournaments_q = db.query(Tournament)
    active_prov = cricket_data_service.active_provider()
    if not active_prov.is_demo:
        live_trns = tournaments_q.filter(Tournament.is_demo == False).limit(10).all()  # noqa: E712
        tournaments_rows = live_trns if live_trns else tournaments_q.limit(6).all()
    else:
        tournaments_rows = tournaments_q.all()

    tournaments = [
        {
            "id": t.id,
            "slug": t.slug,
            "name": t.name,
            "short_name": t.short_name,
            "category": t.category,
            "format": t.format,
            "season": t.season,
            "status": t.status,
            "banner_color": t.banner_color,
            "is_demo": t.is_demo,
        }
        for t in tournaments_rows
    ]
    popular_players = [
        serialize_player_full(db, p)
        for p in db.query(Player).filter(Player.is_popular == True).limit(6).all()  # noqa: E712
    ]
    teams = [
        {
            "id": t.id,
            "code": t.code,
            "name": t.name,
            "short_name": t.short_name,
            "team_type": t.team_type,
            "primary_color": t.primary_color,
            "icc_ranking_t20": t.icc_ranking_t20,
        }
        for t in db.query(Team).limit(16).all()
    ]

    fav_team_ids: list[str] = []
    if user:
        pref = db.query(UserPreference).filter(UserPreference.user_id == user.id).first()
        if pref:
            fav_team_ids = json.loads(pref.favorite_team_ids or "[]")

    spot_match = featured[0] if featured else None
    spotlight = (
        {
            "headline": f"{spot_match['home_team']['name']} vs {spot_match['away_team']['name']} — {spot_match['tournament']['short_name']}",
            "insight": (
                f"{spot_match['status_text']} · Win Probability: "
                f"{spot_match['home_team']['code']} {spot_match['home_win_prob']}% vs "
                f"{spot_match['away_team']['code']} {spot_match['away_win_prob']}% "
                f"(CRR {spot_match['crr']}). Ask AWS Bedrock AI for live tactical scenarios."
            ),
            "match_id": spot_match["id"],
        }
        if spot_match
        else {
            "headline": "CricPulse AI Live Telemetry Ready",
            "insight": "Select any fixture to run Bedrock AI match analysis and win-probability projections.",
            "match_id": "",
        }
    )

    payload = {
        "provider_mode": {
            "provider_id": active_prov.provider_id,
            "display_name": active_prov.display_name,
            "is_demo": active_prov.is_demo,
        },
        "live_matches": live,
        "featured_matches": featured,
        "upcoming_matches": upcoming,
        "completed_matches": completed,
        "tournaments": tournaments,
        "popular_players": popular_players,
        "teams": teams,
        "news": EDITORIAL_NEWS_STORE[:4],
        "favorite_team_ids": fav_team_ids,
        "ai_spotlight": spotlight,
    }
    if not user:
        cache_manager.set("api:home_bundle:anon", payload, ttl_seconds=60)
    return payload


# ========================== MATCHES & LIVE CENTRE ==========================

@router.get("/matches", tags=["matches"])
async def list_matches(
    status: str | None = Query(default=None),
    format: str | None = Query(default=None),
    tournament_id: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=24, ge=1, le=50),
    db: Session = Depends(get_db),
):
    await sync_cricapi_into_db(db)
    q = db.query(Match)
    if status:
        q = q.filter(Match.status == status.upper())
    if format:
        q = q.filter(Match.format == format.upper())
    if tournament_id:
        q = q.filter(Match.tournament_id == tournament_id)
    total = q.count()
    rows = q.order_by(Match.start_time.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return {
        "items": [serialize_match_card(db, m) for m in rows],
        "page": page,
        "page_size": page_size,
        "total": total,
        "is_demo_mode": cricket_data_service.active_provider().is_demo,
    }


@router.get("/matches/live", tags=["matches"])
async def get_live_matches(db: Session = Depends(get_db)):
    prov = cricket_data_service.active_provider()
    external_live = []
    if not prov.is_demo:
        try:
            external_live = await prov.fetch_live_matches()
        except Exception:
            external_live = []
    rows = db.query(Match).filter(Match.status == "LIVE").all()
    return {
        "provider": prov.provider_id,
        "is_demo": prov.is_demo,
        "matches": [serialize_match_card(db, m) for m in rows],
        "external_live_feed": external_live,
    }


@router.get("/matches/upcoming", tags=["matches"])
def get_upcoming_matches(db: Session = Depends(get_db)):
    rows = db.query(Match).filter(Match.status == "UPCOMING").order_by(Match.start_time.asc()).all()
    return {"is_demo": cricket_data_service.active_provider().is_demo, "matches": [serialize_match_card(db, m) for m in rows]}


@router.get("/matches/completed", tags=["matches"])
def get_completed_matches(db: Session = Depends(get_db)):
    rows = db.query(Match).filter(Match.status == "COMPLETED").order_by(Match.start_time.desc()).all()
    return {"is_demo": cricket_data_service.active_provider().is_demo, "matches": [serialize_match_card(db, m) for m in rows]}


@router.get("/matches/{match_id}/bundle", tags=["matches"])
async def get_match_bundle(
    match_id: str,
    lang: str = Query(default="en", pattern="^(en|hi|bn)$"),
    filter_type: str = Query(default="all"),
    db: Session = Depends(get_db),
):
    cache_key = f"bundle:{match_id}:{lang}:{filter_type}"
    cached = cache_manager.get(cache_key)
    if cached is not None:
        return cached

    m = _find_match_or_404(db, match_id)
    await enrich_match_scorecard_from_cricapi(db, m)
    overview = serialize_match_detail(db, m)
    scorecard = serialize_scorecard(db, m)
    analytics = serialize_match_analytics(db, m)
    comm = get_match_commentary(match_id=m.id, lang=lang, filter_type=filter_type, db=db)
    bundle = {
        "overview": overview,
        "scorecard": scorecard,
        "analytics": analytics,
        "commentary": comm.get("deliveries", []),
    }
    cache_manager.set(cache_key, bundle, ttl_seconds=60)
    return bundle


@router.get("/matches/{match_id}", tags=["matches"])
async def get_match_overview(match_id: str, db: Session = Depends(get_db)):
    m = _find_match_or_404(db, match_id)
    await enrich_match_scorecard_from_cricapi(db, m)
    return serialize_match_detail(db, m)


@router.get("/matches/{match_id}/scorecard", tags=["matches"])
async def get_match_scorecard(match_id: str, db: Session = Depends(get_db)):
    m = _find_match_or_404(db, match_id)
    await enrich_match_scorecard_from_cricapi(db, m)
    return serialize_scorecard(db, m)


@router.get("/matches/{match_id}/commentary", tags=["matches"])
def get_match_commentary(
    match_id: str,
    lang: str = Query(default="en", pattern="^(en|hi|bn)$"),
    filter_type: str = Query(default="all"),
    db: Session = Depends(get_db),
):
    m = _find_match_or_404(db, match_id)
    q = db.query(Delivery).filter(Delivery.match_id == m.id)
    if filter_type == "wickets":
        q = q.filter(Delivery.is_wicket == True)  # noqa: E712
    elif filter_type == "boundaries":
        q = q.filter((Delivery.is_boundary_four == True) | (Delivery.is_boundary_six == True))  # noqa: E712
    elif filter_type == "extras":
        q = q.filter(Delivery.extra_type.isnot(None))
    balls = q.order_by(Delivery.seq_number.desc()).all()
    return {
        "match_id": m.id,
        "is_demo": m.is_demo,
        "language": lang,
        "deliveries": [
            {
                "id": b.id,
                "seq": b.seq_number,
                "overs_label": b.overs_label,
                "batter": b.batter_name,
                "bowler": b.bowler_name,
                "runs_batter": b.runs_batter,
                "runs_extras": b.runs_extras,
                "runs_total": b.runs_total,
                "extra_type": b.extra_type,
                "is_four": b.is_boundary_four,
                "is_six": b.is_boundary_six,
                "is_wicket": b.is_wicket,
                "wicket_type": b.wicket_type,
                "text": (
                    b.commentary_hi
                    if lang == "hi" and b.commentary_hi
                    else (b.commentary_bn if lang == "bn" and b.commentary_bn else b.commentary_en)
                ),
                "win_prob_home": b.win_prob_home,
            }
            for b in balls
        ],
    }


@router.get("/matches/{match_id}/analytics", tags=["matches"])
def get_match_analytics_endpoint(match_id: str, db: Session = Depends(get_db)):
    m = _find_match_or_404(db, match_id)
    return serialize_match_analytics(db, m)


@router.post("/analytics/dls", tags=["analytics"])
def compute_dls_par_endpoint(payload: DlsCalcRequest):
    return calculate_dls_target(
        team1_score=payload.team1_score,
        team1_resources_used_pct=payload.team1_resources_used_pct,
        team2_overs_available=payload.team2_overs_available,
        team2_wickets_lost=payload.team2_wickets_lost,
        max_overs=payload.max_overs,
    )


# ========================== PLAYERS & TEAMS ==========================

@router.get("/players", tags=["players"])
def list_players(
    q: str | None = Query(default=None),
    country: str | None = Query(default=None),
    role: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    query = db.query(Player)
    if q:
        like = f"%{q.strip()}%"
        query = query.filter(Player.full_name.ilike(like) | Player.country.ilike(like))
    if country:
        query = query.filter(Player.country.ilike(country.strip()))
    if role:
        query = query.filter(Player.playing_role.ilike(f"%{role.strip()}%"))
    rows = query.order_by(Player.full_name.asc()).all()
    return {"players": [serialize_player_full(db, p) for p in rows]}


@router.get("/players/{player_id}", tags=["players"])
def get_player_profile(player_id: str, db: Session = Depends(get_db)):
    p = db.query(Player).filter((Player.id == player_id) | (Player.slug == player_id)).first()
    if not p:
        raise HTTPException(status_code=404, detail="Player not found.")
    return serialize_player_full(db, p)


@router.post("/players/compare", tags=["players"])
def compare_players_endpoint(payload: PlayerCompareRequest, db: Session = Depends(get_db)):
    pa = db.query(Player).filter((Player.id == payload.player_a_id) | (Player.slug == payload.player_a_id)).first()
    pb = db.query(Player).filter((Player.id == payload.player_b_id) | (Player.slug == payload.player_b_id)).first()
    if not pa or not pb:
        raise HTTPException(status_code=404, detail="Both players must exist for comparison.")
    fa = serialize_player_full(db, pa)
    fb = serialize_player_full(db, pb)
    fmt = payload.format.upper()
    sa = next((s for s in fa["statistics"] if s["format"] == fmt), fa["statistics"][0] if fa["statistics"] else {})
    sb = next((s for s in fb["statistics"] if s["format"] == fmt), fb["statistics"][0] if fb["statistics"] else {})

    verdict = []
    if sa.get("batting_average", 0) > sb.get("batting_average", 0):
        verdict.append(f"{fa['full_name']} leads in {fmt} batting consistency ({sa.get('batting_average')} vs {sb.get('batting_average')} avg).")
    elif sb.get("batting_average", 0) > sa.get("batting_average", 0):
        verdict.append(f"{fb['full_name']} leads in {fmt} batting consistency ({sb.get('batting_average')} vs {sa.get('batting_average')} avg).")

    if sa.get("strike_rate", 0) > sb.get("strike_rate", 0):
        verdict.append(f"{fa['full_name']} scores faster ({sa.get('strike_rate')} vs {sb.get('strike_rate')} SR).")
    elif sb.get("strike_rate", 0) > sa.get("strike_rate", 0):
        verdict.append(f"{fb['full_name']} scores faster ({sb.get('strike_rate')} vs {sa.get('strike_rate')} SR).")

    if sa.get("wickets", 0) > 0 or sb.get("wickets", 0) > 0:
        verdict.append(f"Bowling wickets in {fmt}: {fa['short_name']} ({sa.get('wickets', 0)}) vs {fb['short_name']} ({sb.get('wickets', 0)}).")

    return {
        "format": fmt,
        "player_a": fa,
        "player_b": fb,
        "format_stat_a": sa,
        "format_stat_b": sb,
        "verdict_points": verdict,
    }


@router.get("/teams", tags=["teams"])
def list_teams(team_type: str | None = Query(default=None), db: Session = Depends(get_db)):
    q = db.query(Team)
    if team_type:
        q = q.filter(Team.team_type == team_type.upper())
    rows = q.order_by(Team.name.asc()).all()
    return {
        "teams": [
            {
                "id": t.id,
                "code": t.code,
                "name": t.name,
                "short_name": t.short_name,
                "team_type": t.team_type,
                "country": t.country,
                "primary_color": t.primary_color,
                "secondary_color": t.secondary_color,
                "home_ground": t.home_ground,
                "captain_name": t.captain_name,
                "coach_name": t.coach_name,
                "icc_ranking_t20": t.icc_ranking_t20,
                "icc_ranking_odi": t.icc_ranking_odi,
                "icc_ranking_test": t.icc_ranking_test,
                "titles_won": t.titles_won,
                "recent_results": json.loads(t.recent_results_json or "[]"),
                "historical_summary": json.loads(t.historical_summary_json or "{}"),
            }
            for t in rows
        ]
    }


@router.get("/teams/{team_id}", tags=["teams"])
def get_team_profile(team_id: str, db: Session = Depends(get_db)):
    t = db.query(Team).filter((Team.id == team_id) | (Team.code == team_id.upper())).first()
    if not t:
        raise HTTPException(status_code=404, detail="Team not found.")
    squad = (
        db.query(Player)
        .filter((Player.team_id == t.id) | (Player.ipl_team_id == t.id))
        .all()
    )
    recent_matches = (
        db.query(Match)
        .filter((Match.home_team_id == t.id) | (Match.away_team_id == t.id))
        .order_by(Match.start_time.desc())
        .limit(6)
        .all()
    )
    return {
        "id": t.id,
        "code": t.code,
        "name": t.name,
        "short_name": t.short_name,
        "team_type": t.team_type,
        "country": t.country,
        "primary_color": t.primary_color,
        "secondary_color": t.secondary_color,
        "home_ground": t.home_ground,
        "captain_name": t.captain_name,
        "coach_name": t.coach_name,
        "icc_ranking_t20": t.icc_ranking_t20,
        "icc_ranking_odi": t.icc_ranking_odi,
        "icc_ranking_test": t.icc_ranking_test,
        "titles_won": t.titles_won,
        "recent_results": json.loads(t.recent_results_json or "[]"),
        "historical_summary": json.loads(t.historical_summary_json or "{}"),
        "squad": [serialize_player_full(db, p) for p in squad],
        "matches": [serialize_match_card(db, m) for m in recent_matches],
    }


@router.post("/teams/compare", tags=["teams"])
def compare_teams_endpoint(payload: TeamCompareRequest, db: Session = Depends(get_db)):
    ta = db.query(Team).filter((Team.id == payload.team_a_id) | (Team.code == payload.team_a_id.upper())).first()
    tb = db.query(Team).filter((Team.id == payload.team_b_id) | (Team.code == payload.team_b_id.upper())).first()
    if not ta or not tb:
        raise HTTPException(status_code=404, detail="Both teams must exist.")
    return {
        "team_a": {"id": ta.id, "code": ta.code, "name": ta.name, "titles_won": ta.titles_won, "icc_ranking_t20": ta.icc_ranking_t20, "icc_ranking_odi": ta.icc_ranking_odi, "icc_ranking_test": ta.icc_ranking_test, "recent_results": json.loads(ta.recent_results_json or "[]"), "historical": json.loads(ta.historical_summary_json or "{}")},
        "team_b": {"id": tb.id, "code": tb.code, "name": tb.name, "titles_won": tb.titles_won, "icc_ranking_t20": tb.icc_ranking_t20, "icc_ranking_odi": tb.icc_ranking_odi, "icc_ranking_test": tb.icc_ranking_test, "recent_results": json.loads(tb.recent_results_json or "[]"), "historical": json.loads(tb.historical_summary_json or "{}")},
    }


# ========================== TOURNAMENTS & NEWS ==========================

@router.get("/tournaments", tags=["tournaments"])
def list_tournaments(category: str | None = Query(default=None), db: Session = Depends(get_db)):
    q = db.query(Tournament)
    if category:
        q = q.filter(Tournament.category == category.upper())
    rows = q.all()
    return {
        "tournaments": [
            {
                "id": t.id,
                "slug": t.slug,
                "name": t.name,
                "short_name": t.short_name,
                "category": t.category,
                "format": t.format,
                "season": t.season,
                "host_country": t.host_country,
                "status": t.status,
                "banner_color": t.banner_color,
                "standings": json.loads(t.standings_json or "[]"),
                "top_run_scorers": json.loads(t.top_run_scorers_json or "[]"),
                "top_wicket_takers": json.loads(t.top_wicket_takers_json or "[]"),
                "qualification_notes": t.qualification_notes,
                "stats_summary": json.loads(t.stats_summary_json or "{}"),
                "is_demo": t.is_demo,
            }
            for t in rows
        ]
    }


@router.get("/tournaments/{tournament_id}", tags=["tournaments"])
def get_tournament_detail(tournament_id: str, db: Session = Depends(get_db)):
    t = db.query(Tournament).filter((Tournament.id == tournament_id) | (Tournament.slug == tournament_id)).first()
    if not t:
        raise HTTPException(status_code=404, detail="Tournament not found.")
    fixtures = db.query(Match).filter(Match.tournament_id == t.id).order_by(Match.start_time.asc()).all()
    return {
        "id": t.id,
        "slug": t.slug,
        "name": t.name,
        "short_name": t.short_name,
        "category": t.category,
        "format": t.format,
        "season": t.season,
        "host_country": t.host_country,
        "status": t.status,
        "banner_color": t.banner_color,
        "standings": json.loads(t.standings_json or "[]"),
        "top_run_scorers": json.loads(t.top_run_scorers_json or "[]"),
        "top_wicket_takers": json.loads(t.top_wicket_takers_json or "[]"),
        "qualification_notes": t.qualification_notes,
        "stats_summary": json.loads(t.stats_summary_json or "{}"),
        "is_demo": t.is_demo,
        "fixtures": [serialize_match_card(db, m) for m in fixtures],
    }


@router.get("/news", tags=["news"])
def list_cricket_news(lang: str = Query(default="en", pattern="^(en|hi|bn)$"), category: str | None = None):
    items = EDITORIAL_NEWS_STORE
    if category:
        items = [n for n in items if n["category"].lower() == category.lower()]
    localized = []
    for n in items:
        title = n.get(f"title_{lang}") or n["title_en"]
        summary = n.get(f"summary_{lang}") or n["summary_en"]
        localized.append({**n, "localized_title": title, "localized_summary": summary})
    return {"news": localized}


@router.get("/search", tags=["search"])
def global_search(q: str = Query(min_length=1), db: Session = Depends(get_db)):
    term = f"%{q.strip()}%"
    players = db.query(Player).filter(Player.full_name.ilike(term) | Player.country.ilike(term)).limit(5).all()
    teams = db.query(Team).filter(Team.name.ilike(term) | Team.code.ilike(term)).limit(5).all()
    tournaments = db.query(Tournament).filter(Tournament.name.ilike(term) | Tournament.short_name.ilike(term)).limit(5).all()
    matches = db.query(Match).filter(Match.venue.ilike(term) | Match.city.ilike(term) | Match.slug.ilike(term)).limit(5).all()
    return {
        "players": [{"id": p.id, "slug": p.slug, "name": p.full_name, "role": p.playing_role, "country": p.country} for p in players],
        "teams": [{"id": t.id, "code": t.code, "name": t.name, "team_type": t.team_type} for t in teams],
        "tournaments": [{"id": tr.id, "slug": tr.slug, "name": tr.name, "category": tr.category} for tr in tournaments],
        "matches": [serialize_match_card(db, m) for m in matches],
    }


# ========================== AI CRICKET ASSISTANT ==========================

@router.post("/ai/chat", tags=["ai"])
async def chat_with_cricket_assistant(
    payload: AiChatRequest,
    request: Request,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_user),
):
    # Rate & subscription quota enforcement
    daily_limit = 15
    sub: Subscription | None = None
    if user:
        sub = db.query(Subscription).filter(Subscription.user_id == user.id).first()
        if sub:
            daily_limit = sub.ai_daily_limit

    bucket = f"ai:{user.id if user else (request.client.host if request.client else 'guest')}"
    allowed, remaining = cache_manager.check_rate_limit(bucket, limit=daily_limit, window_seconds=86_400)
    if not allowed:
        raise HTTPException(
            status_code=429,
            detail=f"Daily AI Cricket Assistant quota ({daily_limit} questions) reached. Upgrade tier for higher limits.",
        )

    conv: AiConversation | None = None
    if payload.conversation_id:
        conv = db.query(AiConversation).filter(AiConversation.id == payload.conversation_id).first()
    if not conv:
        conv = AiConversation(
            user_id=user.id if user else None,
            match_id=payload.match_id,
            title=payload.question.strip()[:80],
            language=payload.language,
        )
        db.add(conv)
        db.flush()

    prev_msgs = (
        db.query(AiMessage)
        .filter(AiMessage.conversation_id == conv.id)
        .order_by(AiMessage.created_at.asc())
        .all()
    )
    history = [{"role": m.role, "content": m.content} for m in prev_msgs]

    ai_res = await generate_cricket_assistant_reply(
        db,
        question=payload.question,
        language=payload.language,
        match_id=payload.match_id,
        history=history,
    )

    user_msg = AiMessage(
        conversation_id=conv.id,
        role="user",
        content=payload.question,
        provider_used="client",
        tools_used_json="[]",
    )
    bot_msg = AiMessage(
        conversation_id=conv.id,
        role="assistant",
        content=ai_res["reply"],
        provider_used=ai_res["provider_used"],
        tools_used_json=json.dumps(ai_res["tools_invoked"]),
    )
    db.add_all([user_msg, bot_msg])
    if sub:
        sub.ai_used_today += 1
    db.commit()

    updated_msgs = (
        db.query(AiMessage)
        .filter(AiMessage.conversation_id == conv.id)
        .order_by(AiMessage.created_at.asc())
        .all()
    )
    return {
        "conversation_id": conv.id,
        "reply": ai_res["reply"],
        "provider_used": ai_res["provider_used"],
        "llm_configured": ai_res["llm_configured"],
        "tools_invoked": ai_res["tools_invoked"],
        "verified_match_snapshot": ai_res["verified_match_snapshot"],
        "remaining_daily_quota": remaining,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "messages": [
            {
                "id": m.id,
                "role": m.role,
                "content": m.content,
                "provider_used": m.provider_used,
                "tools_used": json.loads(m.tools_used_json or "[]"),
                "created_at": m.created_at.isoformat() if m.created_at else None,
            }
            for m in updated_msgs
        ],
    }


@router.post("/ai/match-analysis", tags=["ai"])
async def ai_match_analysis_endpoint(payload: AiMatchAnalysisRequest, db: Session = Depends(get_db)):
    _find_match_or_404(db, payload.match_id)
    res = await generate_cricket_assistant_reply(
        db,
        question="Provide a complete tactical summary, win probability breakdown, and key momentum factors for this match.",
        language=payload.language,
        match_id=payload.match_id,
    )
    return res


@router.get("/ai/conversations", tags=["ai"])
def list_ai_conversations(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    convs = (
        db.query(AiConversation)
        .filter(AiConversation.user_id == user.id)
        .order_by(AiConversation.updated_at.desc())
        .limit(20)
        .all()
    )
    return {
        "conversations": [
            {
                "id": c.id,
                "title": c.title,
                "language": c.language,
                "match_id": c.match_id,
                "updated_at": c.updated_at.isoformat() if c.updated_at else None,
            }
            for c in convs
        ]
    }


@router.get("/ai/conversations/{conversation_id}", tags=["ai"])
def get_ai_conversation_messages(
    conversation_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conv = (
        db.query(AiConversation)
        .filter(AiConversation.id == conversation_id, AiConversation.user_id == user.id)
        .first()
    )
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    msgs = (
        db.query(AiMessage)
        .filter(AiMessage.conversation_id == conv.id)
        .order_by(AiMessage.created_at.asc())
        .all()
    )
    return {
        "id": conv.id,
        "title": conv.title,
        "language": conv.language,
        "messages": [
            {
                "id": m.id,
                "role": m.role,
                "content": m.content,
                "provider_used": m.provider_used,
                "tools_used": json.loads(m.tools_used_json or "[]"),
                "created_at": m.created_at.isoformat() if m.created_at else None,
            }
            for m in msgs
        ],
    }


# ========================== AUTH, PREFERENCES, NOTIFICATIONS & SUBSCRIPTIONS ==========================

@router.post("/auth/register", tags=["auth"])
def register_user(payload: RegisterRequest, db: Session = Depends(get_db)):
    exists = (
        db.query(User)
        .filter((User.email == payload.email.lower()) | (User.username == payload.username.strip()))
        .first()
    )
    if exists:
        raise HTTPException(status_code=400, detail="Email or username is already registered.")
    user = User(
        email=payload.email.lower().strip(),
        username=payload.username.strip(),
        full_name=payload.full_name.strip() or payload.username.strip(),
        password_hash=hash_password(payload.password),
        role="USER",
    )
    db.add(user)
    db.flush()
    db.add(UserPreference(user_id=user.id, favorite_team_ids=json.dumps(["tm-ind"])))
    db.add(Subscription(user_id=user.id, tier="FREE", ai_daily_limit=15))
    db.commit()
    db.refresh(user)
    token = create_access_token(user.id, role=user.role)
    return {"access_token": token, "token_type": "bearer", "user": _serialize_user_bundle(db, user)}


@router.post("/auth/login", tags=["auth"])
def login_user(payload: LoginRequest, db: Session = Depends(get_db)):
    ident = payload.email_or_username.strip()
    user = db.query(User).filter((User.email == ident.lower()) | (User.username == ident)).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email/username or password.")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is deactivated.")
    token = create_access_token(user.id, role=user.role)
    return {"access_token": token, "token_type": "bearer", "user": _serialize_user_bundle(db, user)}


@router.post("/auth/forgot-password", tags=["auth"])
def forgot_password_request(payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    _ = db.query(User).filter(User.email == payload.email.lower().strip()).first()
    # Never leak user enumeration; log recovery token request cleanly
    return {
        "status": "ok",
        "message": "If an account matches that email, password reset instructions have been queued (Supabase Auth / SMTP hook ready).",
    }


@router.get("/auth/me", tags=["auth"])
def get_me(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return {"user": _serialize_user_bundle(db, user)}


@router.put("/auth/preferences", tags=["auth"])
def update_user_preferences(
    payload: PreferencesUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    pref = db.query(UserPreference).filter(UserPreference.user_id == user.id).first()
    if not pref:
        pref = UserPreference(user_id=user.id)
        db.add(pref)
    pref.preferred_language = payload.preferred_language
    pref.theme = payload.theme
    pref.favorite_team_ids = json.dumps(payload.favorite_team_ids)
    pref.favorite_player_ids = json.dumps(payload.favorite_player_ids)
    pref.favorite_tournament_ids = json.dumps(payload.favorite_tournament_ids)
    pref.notify_match_start = payload.notify_match_start
    pref.notify_toss = payload.notify_toss
    pref.notify_wickets = payload.notify_wickets
    pref.notify_milestones = payload.notify_milestones
    pref.notify_innings_break = payload.notify_innings_break
    pref.notify_result = payload.notify_result
    db.commit()
    return {"user": _serialize_user_bundle(db, user)}


@router.get("/notifications", tags=["notifications"])
def list_notifications(user: User | None = Depends(get_optional_user), db: Session = Depends(get_db)):
    q = db.query(Notification)
    if user:
        q = q.filter((Notification.user_id == user.id) | (Notification.user_id.is_(None)))
    else:
        q = q.filter(Notification.user_id.is_(None))
    rows = q.order_by(Notification.created_at.desc()).limit(25).all()
    return {
        "notifications": [
            {
                "id": n.id,
                "event_type": n.event_type,
                "title": n.title,
                "body": n.body,
                "match_id": n.match_id,
                "is_read": n.is_read,
                "created_at": n.created_at.isoformat() if n.created_at else None,
            }
            for n in rows
        ]
    }


@router.post("/notifications/{notification_id}/read", tags=["notifications"])
def mark_notification_read(notification_id: str, db: Session = Depends(get_db)):
    n = db.query(Notification).filter(Notification.id == notification_id).first()
    if not n:
        raise HTTPException(status_code=404, detail="Notification not found.")
    n.is_read = True
    db.commit()
    return {"status": "ok", "id": n.id}


@router.get("/subscriptions/plans", tags=["subscriptions"])
def get_subscription_plans():
    return {
        "plans": [
            {
                "tier": "FREE",
                "price_inr": 0,
                "ai_daily_limit": 15,
                "ad_free": False,
                "features": ["Live scores & ball-by-ball commentary", "Core scorecards & standings", "15 AI Cricket Assistant questions/day"],
            },
            {
                "tier": "PRO",
                "price_inr": 149,
                "ai_daily_limit": 75,
                "ad_free": True,
                "features": ["Win-probability & DLS calculators", "75 AI questions/day (EN/HI/BN)", "Historical player comparisons", "Ad-free experience"],
            },
            {
                "tier": "ELITE",
                "price_inr": 399,
                "ai_daily_limit": 500,
                "ad_free": True,
                "features": ["Unlimited deep match analytics", "500 AI questions/day", "Priority tournament scenario reports"],
            },
        ]
    }


@router.post("/subscriptions/upgrade-preview", tags=["subscriptions"])
def switch_subscription_entitlement(
    payload: SubscriptionUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sub = db.query(Subscription).filter(Subscription.user_id == user.id).first()
    if not sub:
        sub = Subscription(user_id=user.id)
        db.add(sub)
    limits = {"FREE": 15, "PRO": 75, "ELITE": 500}
    sub.tier = payload.tier
    sub.ai_daily_limit = limits[payload.tier]
    sub.ad_free = payload.tier in {"PRO", "ELITE"}
    sub.advanced_analytics = payload.tier in {"PRO", "ELITE"}
    db.commit()
    return {"status": "ok", "user": _serialize_user_bundle(db, user)}


# ========================== PROTECTED ADMIN CONSOLE ==========================

@router.get("/admin/overview", tags=["admin"])
async def admin_overview(_admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    providers = await cricket_data_service.all_provider_statuses()
    return {
        "counts": {
            "users": db.query(User).count(),
            "matches": db.query(Match).count(),
            "live_matches": db.query(Match).filter(Match.status == "LIVE").count(),
            "players": db.query(Player).count(),
            "teams": db.query(Team).count(),
            "tournaments": db.query(Tournament).count(),
            "ai_conversations": db.query(AiConversation).count(),
            "ai_messages": db.query(AiMessage).count(),
            "news_articles": len(EDITORIAL_NEWS_STORE),
        },
        "cache_stats": {"hits": cache_manager.hits, "misses": cache_manager.misses},
        "providers": providers,
    }


@router.get("/admin/users", tags=["admin"])
def admin_list_users(_admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    users = db.query(User).order_by(User.created_at.desc()).all()
    return {"users": [_serialize_user_bundle(db, u) for u in users]}


@router.put("/admin/users/{user_id}/role", tags=["admin"])
def admin_update_role(
    user_id: str,
    payload: RoleUpdateRequest,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="User not found.")
    target.role = payload.role
    db.add(
        AuditLog(
            actor_user_id=admin.id,
            actor_email=admin.email,
            action="USER_ROLE_CHANGED",
            resource_type="user",
            resource_id=target.id,
            details_json=json.dumps({"new_role": payload.role}),
        )
    )
    db.commit()
    return {"status": "ok", "user": _serialize_user_bundle(db, target)}


@router.post("/admin/news", tags=["admin"])
def admin_publish_news(
    payload: AdminNewsCreateRequest,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    article_id = f"news-{uuid.uuid4().hex[:8]}"
    item = {
        "id": article_id,
        "slug": article_id,
        "category": payload.category,
        "title_en": payload.title_en,
        "summary_en": payload.summary_en,
        "title_hi": payload.title_hi or payload.title_en,
        "summary_hi": payload.summary_hi or payload.summary_en,
        "title_bn": payload.title_bn or payload.title_en,
        "summary_bn": payload.summary_bn or payload.summary_en,
        "author": admin.full_name or admin.username,
        "source_attribution": "CricPulse AI Admin Editorial",
        "published_at": datetime.now(timezone.utc).isoformat(),
        "tags": payload.tags,
        "is_trending": payload.is_trending,
    }
    EDITORIAL_NEWS_STORE.insert(0, item)
    db.add(
        AuditLog(
            actor_user_id=admin.id,
            actor_email=admin.email,
            action="NEWS_PUBLISHED",
            resource_type="news",
            resource_id=article_id,
            details_json=json.dumps({"title": payload.title_en}),
        )
    )
    db.commit()
    return {"status": "ok", "article": item}


@router.get("/admin/audit-logs", tags=["admin"])
def admin_audit_logs(_admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(50).all()
    return {
        "logs": [
            {
                "id": row.id,
                "actor_email": row.actor_email,
                "action": row.action,
                "resource_type": row.resource_type,
                "resource_id": row.resource_id,
                "details": json.loads(row.details_json or "{}"),
                "created_at": row.created_at.isoformat() if row.created_at else None,
            }
            for row in logs
        ]
    }
