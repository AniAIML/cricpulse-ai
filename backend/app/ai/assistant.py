from __future__ import annotations

import asyncio
import json
from typing import Any
import httpx
from sqlalchemy.orm import Session

from app.analytics.engine import (
    calculate_current_run_rate,
    calculate_dls_target,
    calculate_projected_score,
    calculate_required_run_rate,
    win_prob_engine,
)
from app.core.config import settings
from app.models.entities import Innings, Match, Player, PlayerStatistic, Scorecard, Team, Tournament


def _retrieve_match_tool(db: Session, match_id: str | None) -> dict[str, Any]:
    m = None
    if match_id:
        m = db.query(Match).filter((Match.id == match_id) | (Match.slug == match_id)).first()
    if not m:
        m = db.query(Match).filter(Match.status == "LIVE").order_by(Match.is_featured.desc()).first()
    if not m:
        m = db.query(Match).first()
    if not m:
        return {}

    home = db.query(Team).filter(Team.id == m.home_team_id).first()
    away = db.query(Team).filter(Team.id == m.away_team_id).first()
    innings_rows = db.query(Innings).filter(Innings.match_id == m.id).order_by(Innings.innings_number).all()
    sc = db.query(Scorecard).filter(Scorecard.match_id == m.id).first()

    active_inn = innings_rows[-1] if innings_rows else None
    crr = calculate_current_run_rate(active_inn.runs, active_inn.legal_balls) if active_inn else 0.0
    balls_rem = max(0, (m.max_overs * 6) - (active_inn.legal_balls if active_inn else 0))
    rrr = (
        calculate_required_run_rate(m.target_runs, active_inn.runs, balls_rem)
        if (m.target_runs and active_inn)
        else None
    )
    wp = (
        win_prob_engine.evaluate_match(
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
        if active_inn
        else {}
    )
    proj = (
        calculate_projected_score(
            current_runs=active_inn.runs,
            wickets_lost=active_inn.wickets,
            legal_balls=active_inn.legal_balls,
            max_overs=m.max_overs,
        )
        if active_inn
        else {}
    )

    return {
        "match_id": m.id,
        "title": f"{home.name if home else 'Home'} vs {away.name if away else 'Away'}",
        "home_team": home.name if home else "Home",
        "away_team": away.name if away else "Away",
        "format": m.format,
        "status": m.status,
        "is_demo": m.is_demo,
        "venue": f"{m.venue}, {m.city}",
        "status_text": m.status_text,
        "target_runs": m.target_runs,
        "innings": [
            {
                "innings_number": i.innings_number,
                "team_id": i.batting_team_id,
                "score": f"{i.runs}/{i.wickets} ({i.overs_display} ov)",
            }
            for i in innings_rows
        ],
        "current_run_rate": crr,
        "required_run_rate": rrr,
        "balls_remaining": balls_rem,
        "projected_score": proj,
        "win_probability": wp,
        "summary": sc.summary_en if sc else "",
    }


def _retrieve_player_comparison_tool(db: Session, query_text: str) -> list[dict[str, Any]]:
    q_low = query_text.lower()
    all_players = db.query(Player).all()
    matched = [
        p
        for p in all_players
        if p.full_name.lower() in q_low
        or p.short_name.lower() in q_low
        or any(tok in q_low for tok in p.full_name.lower().split() if len(tok) >= 4)
    ]
    if not matched and ("compare" in q_low or "kohli" in q_low or "rohit" in q_low):
        matched = [p for p in all_players if p.id in {"pl-kohli", "pl-rohit"}]
    result = []
    for p in matched[:3]:
        stats = db.query(PlayerStatistic).filter(PlayerStatistic.player_id == p.id).all()
        result.append(
            {
                "name": p.full_name,
                "country": p.country,
                "role": p.playing_role,
                "formats": {
                    s.format: {
                        "matches": s.matches,
                        "runs": s.runs,
                        "batting_avg": s.batting_average,
                        "strike_rate": s.strike_rate,
                        "hundreds": s.hundreds,
                        "wickets": s.wickets,
                        "economy": s.economy,
                    }
                    for s in stats
                },
            }
        )
    return result


def _retrieve_tournaments_tool(db: Session) -> list[dict[str, Any]]:
    rows = db.query(Tournament).all()
    return [
        {
            "name": t.name,
            "short_name": t.short_name,
            "format": t.format,
            "qualification_notes": t.qualification_notes,
            "standings_top": json.loads(t.standings_json or "[]")[:4],
            "top_scorers": json.loads(t.top_run_scorers_json or "[]")[:2],
        }
        for t in rows
    ]


async def _call_gemini(prompt: str) -> tuple[str | None, str | None]:
    if not settings.gemini_api_key.strip():
        return None, None
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.gemini_model}:generateContent"
    async with httpx.AsyncClient(timeout=18.0) as client:
        resp = await client.post(
            url,
            headers={"Content-Type": "application/json", "x-goog-api-key": settings.gemini_api_key},
            json={
                "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                "generationConfig": {"temperature": 0.25, "maxOutputTokens": 700},
            },
        )
        resp.raise_for_status()
        data = resp.json()
        parts = data.get("candidates", [{}])[0].get("content", {}).get("parts", [])
        text = "".join(p.get("text", "") for p in parts).strip()
        return (text or None), f"gemini:{settings.gemini_model}"


async def _call_openai_compatible(prompt: str) -> tuple[str | None, str | None]:
    if not settings.openai_api_key.strip():
        return None, None
    url = f"{settings.openai_base_url.rstrip('/')}/chat/completions"
    async with httpx.AsyncClient(timeout=18.0) as client:
        resp = await client.post(
            url,
            headers={"Authorization": f"Bearer {settings.openai_api_key}", "Content-Type": "application/json"},
            json={
                "model": settings.openai_model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.25,
                "max_tokens": 700,
            },
        )
        resp.raise_for_status()
        data = resp.json()
        text = data.get("choices", [{}])[0].get("message", {}).get("content", "").strip()
        return (text or None), f"openai:{settings.openai_model}"


def _call_bedrock_sync(prompt: str) -> tuple[str | None, str | None]:
    if not settings.bedrock_enabled:
        return None, None
    import boto3

    client = boto3.client("bedrock-runtime", region_name=settings.bedrock_region)
    for model_id in (settings.bedrock_model, "apac.amazon.nova-lite-v1:0", "amazon.nova-lite-v1:0"):
        try:
            resp = client.converse(
                modelId=model_id,
                messages=[{"role": "user", "content": [{"text": prompt}]}],
                inferenceConfig={"maxTokens": 700, "temperature": 0.25},
            )
            blocks = resp.get("output", {}).get("message", {}).get("content", [])
            text = "".join(b.get("text", "") for b in blocks if isinstance(b, dict)).strip()
            if text:
                return text, f"aws-bedrock:{model_id}"
        except Exception:
            continue
    return None, None


def _deterministic_multilingual_reply(
    *,
    question: str,
    language: str,
    match_ctx: dict[str, Any],
    players_ctx: list[dict[str, Any]],
    tournaments_ctx: list[dict[str, Any]],
    dls_sample: dict[str, Any],
) -> str:
    q = question.lower()
    lang = language.lower() if language.lower() in {"en", "hi", "bn"} else "en"
    demo_tag = " (DEMO MATCH)" if match_ctx.get("is_demo") else ""

    # 1. DLS Explanation
    if "dls" in q or "duckworth" in q or "rain" in q:
        if lang == "hi":
            return (
                "### DLS (डकवर्थ-लुईस-स्टर्न) नियम सरल भाषा में\n"
                "- क्रिकेट में DLS नियम केवल ओवरों के आधार पर नहीं, बल्कि **शेष ओवर + हाथ में बचे विकेट (Resources %)** के आधार पर लक्ष्य तय करता है।\n"
                f"- **उदाहरण:** यदि टीम 1 ने 20 ओवर में 180 रन (100% रिसोर्स) बनाए और बारिश के कारण टीम 2 को 15 ओवर (80.8% रिसोर्स) मिले, तो पार स्कोर `{dls_sample['par_score']}` और नया लक्ष्य **`{dls_sample['revised_target']}`** होगा।\n"
                "- *नोट: वैकल्पिक AI कुंजी (`GEMINI_API_KEY` / `OPENAI_API_KEY`) जोड़ने पर और विस्तृत संवादात्मक उत्तर मिलते हैं।*"
            )
        if lang == "bn":
            return (
                "### সহজ ভাষায় DLS (ডাকওয়ার্থ-লুইস-স্টার্ন) নিয়ম\n"
                "- DLS পদ্ধতি শুধুমাত্র ওভার নয়, **বাকি ওভার এবং হাতে থাকা উইকেটের (Resources %)** ওপর ভিত্তি করে নতুন টার্গেট নির্ধারণ করে।\n"
                f"- **উদাহরণ:** প্রথম দল ২০ ওভারে ১৮০ রান করলে এবং বৃষ্টির পর দ্বিতীয় দল ১৫ ওভার পেলে পার স্কোর হবে `{dls_sample['par_score']}` এবং জয়ের নতুন লক্ষ্য হবে **`{dls_sample['revised_target']}`**।"
            )
        return (
            "### Duckworth-Lewis-Stern (DLS) Method in Simple Language\n"
            "- DLS adjusts targets in rain-affected matches using **combined batting resources** (**overs remaining + wickets in hand**), rather than simple run-rate division.\n"
            f"- **Verified Calculation Example:** If Team 1 scores `180` using `100%` resources and rain trims Team 2's chase to `15.0` overs with 10 wickets intact (`{dls_sample['team2_resources_pct']}%` resources), the **DLS Par Score is `{dls_sample['par_score']}`** and the **Revised Target is `{dls_sample['revised_target']}`**.\n"
            "- Lose early wickets before a rain break and your remaining resource % drops sharply, raising the par score."
        )

    # 2. Player Comparison
    if len(players_ctx) >= 2 or "compare" in q:
        p1 = players_ctx[0] if len(players_ctx) > 0 else {"name": "Player A", "formats": {}}
        p2 = players_ctx[1] if len(players_ctx) > 1 else {"name": "Player B", "formats": {}}
        f1_t20 = p1.get("formats", {}).get("T20I", {})
        f2_t20 = p2.get("formats", {}).get("T20I", {})
        f1_odi = p1.get("formats", {}).get("ODI", {})
        f2_odi = p2.get("formats", {}).get("ODI", {})

        if lang == "hi":
            return (
                f"### खिलाड़ी तुलना: {p1['name']} बनाम {p2['name']}\n"
                f"- **ODI रिकॉर्ड:** {p1['name']} (`{f1_odi.get('runs', 0)}` रन, औसत `{f1_odi.get('batting_avg', 0)}`, शतक `{f1_odi.get('hundreds', 0)}`) बनाम "
                f"{p2['name']} (`{f2_odi.get('runs', 0)}` रन, औसत `{f2_odi.get('batting_avg', 0)}`, शतक `{f2_odi.get('hundreds', 0)}`)।\n"
                f"- **T20I स्ट्राइक रेट:** {p1['name']} (`{f1_t20.get('strike_rate', 0)}`, औसत `{f1_t20.get('batting_avg', 0)}`) बनाम "
                f"{p2['name']} (`{f2_t20.get('strike_rate', 0)}`, औसत `{f2_t20.get('batting_avg', 0)}`)।\n"
                "- **निष्कर्ष:** लक्ष्य का पीछा करते हुए स्थिरता में विराट आगे हैं, जबकि पावरप्ले में विस्फोटक शुरुआत देने में रोहित बढ़त रखते हैं।"
            )
        if lang == "bn":
            return (
                f"### খেলোয়াড় তুলনা: {p1['name']} বনাম {p2['name']}\n"
                f"- **ওয়ানডে (ODI):** {p1['name']} (`{f1_odi.get('runs', 0)}` রান, গড় `{f1_odi.get('batting_avg', 0)}`) বনাম {p2['name']} (`{f2_odi.get('runs', 0)}` রান, গড় `{f2_odi.get('batting_avg', 0)}`)।\n"
                f"- **টি-টোয়েন্টি (T20I):** {p1['name']} (স্ট্রাইক রেট `{f1_t20.get('strike_rate', 0)}`) বনাম {p2['name']} (স্ট্রাইক রেট `{f2_t20.get('strike_rate', 0)}`)।"
            )
        return (
            f"### Head-to-Head Player Comparison: {p1['name']} vs {p2['name']}\n"
            f"- **ODI Career:** **{p1['name']}** (`{f1_odi.get('runs', 0)}` runs @ `{f1_odi.get('batting_avg', 0)}` avg, `{f1_odi.get('hundreds', 0)}` 100s) vs **{p2['name']}** (`{f2_odi.get('runs', 0)}` runs @ `{f2_odi.get('batting_avg', 0)}` avg, `{f2_odi.get('hundreds', 0)}` 100s).\n"
            f"- **T20I Impact:** **{p1['name']}** (`{f1_t20.get('runs', 0)}` runs, `{f1_t20.get('batting_avg', 0)}` avg, `{f1_t20.get('strike_rate', 0)}` SR) vs **{p2['name']}** (`{f2_t20.get('runs', 0)}` runs, `{f2_t20.get('batting_avg', 0)}` avg, `{f2_t20.get('strike_rate', 0)}` SR).\n"
            "- **Tactical Takeaway:** Higher average anchors middle-overs chases reliably, while superior boundary/six frequency maximizes Powerplay leverage."
        )

    # 3. Tournament / Qualification
    if "qualif" in q or "tournament" in q or "standings" in q or "table" in q:
        trn = tournaments_ctx[0] if tournaments_ctx else {}
        return (
            f"### Tournament & Qualification Analysis — {trn.get('name', 'Active Series')}\n"
            f"- **Scenario:** {trn.get('qualification_notes', 'Top teams advance on points and NRR.')}\n"
            f"- **Current Leaders:** "
            + ", ".join(f"**{r['team_code']}** ({r['pts']} pts, NRR {r['nrr']})" for r in trn.get("standings_top", []))
            + "\n- **Top Run Scorers:** "
            + ", ".join(f"{s['player_name']} ({s['runs']} runs)" for s in trn.get("top_scorers", []))
        )

    # 4. Default Live Match / Win Probability / RRR / Momentum Analysis
    wp = match_ctx.get("win_probability", {})
    home_wp = wp.get("home_win_prob", 50.0)
    away_wp = wp.get("away_win_prob", 50.0)
    crr = match_ctx.get("current_run_rate", 0.0)
    rrr = match_ctx.get("required_run_rate")
    title = match_ctx.get("title", "Featured Match")

    if lang == "hi":
        return (
            f"### मैच विश्लेषण: {title}{demo_tag}\n"
            f"- **वर्तमान स्थिति:** {match_ctx.get('status_text', '')}\n"
            f"- **रन रेट:** वर्तमान रन रेट (CRR) **`{crr}`**"
            + (f" | आवश्यक रन रेट (RRR) **`{rrr}`**" if rrr is not None else "")
            + f"\n- **जीत की सांख्यिकीय संभावना:** **{match_ctx.get('home_team')} `{home_wp}%`** बनाम **{match_ctx.get('away_team')} `{away_wp}%`** (±{wp.get('uncertainty_margin', 5)}% अनिश्चितता)।\n"
            f"- **मोमेंटम:** {wp.get('momentum_label', 'संतुलित मुकाबला')} — हाथ में विकेट होने से डेथ ओवर्स में बल्लेबाजी टीम को फायदा है।"
        )
    if lang == "bn":
        return (
            f"### ম্যাচ বিশ্লেষণ: {title}{demo_tag}\n"
            f"- **বর্তমান অবস্থা:** {match_ctx.get('status_text', '')}\n"
            f"- **রান রেট:** বর্তমান রান রেট (CRR) **`{crr}`**"
            + (f" | প্রয়োজনীয় রান রেট (RRR) **`{rrr}`**" if rrr is not None else "")
            + f"\n- **জয়ের পরিসংখ্যানগত সম্ভাবনা:** **{match_ctx.get('home_team')} `{home_wp}%`** বনাম **{match_ctx.get('away_team')} `{away_wp}%`**।\n"
            f"- **মোমেন্টাম:** {wp.get('momentum_label', 'ভারসাম্যপূর্ণ ম্যাচ')}।"
        )

    return (
        f"### CricPulse AI Match Intelligence — {title}{demo_tag}\n"
        f"- **Match Situation:** {match_ctx.get('status_text', '')}\n"
        f"- **Run-Rate Telemetry:** Current Run Rate **`{crr}`**"
        + (f" | Required Run Rate **`{rrr}`** (`{match_ctx.get('balls_remaining')}` balls left)" if rrr is not None else "")
        + f"\n- **Statistical Win Estimate (`{wp.get('model_version', 'v1')}`):** **{match_ctx.get('home_team')} `{home_wp}%`** vs **{match_ctx.get('away_team')} `{away_wp}%`** *(±{wp.get('uncertainty_margin', 5.0)}% confidence band — analytical estimate, not guaranteed)*.\n"
        f"- **Key Momentum Drivers:** {wp.get('momentum_label', 'Balanced')}. {match_ctx.get('summary', '')}\n"
        "- *Tip: Configure `GEMINI_API_KEY` or `OPENAI_API_KEY` in `.env` anytime to upgrade from deterministic synthesis to generative LLM narration.*"
    )


async def generate_cricket_assistant_reply(
    db: Session,
    *,
    question: str,
    language: str = "en",
    match_id: str | None = None,
    history: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    """
    Executes verified backend cricket tools first, then generates a response via the configured
    LLM provider (Gemini Free Tier / OpenAI-compatible / AWS Bedrock) or deterministic fallback.
    """
    tools_invoked: list[str] = ["match_context_tool", "analytics_winprob_tool"]
    match_ctx = _retrieve_match_tool(db, match_id)
    players_ctx = _retrieve_player_comparison_tool(db, question)
    if players_ctx:
        tools_invoked.append("player_statistics_tool")
    tournaments_ctx = _retrieve_tournaments_tool(db)
    if any(k in question.lower() for k in ("tournament", "ipl", "table", "qualif", "performing")):
        tools_invoked.append("tournament_standings_tool")

    dls_sample = calculate_dls_target(
        team1_score=180,
        team1_resources_used_pct=100.0,
        team2_overs_available=15.0,
        team2_wickets_lost=0,
        max_overs=20,
    )
    if "dls" in question.lower() or "rain" in question.lower():
        tools_invoked.append("dls_calculator_tool")

    lang_name = {"en": "English", "hi": "Hindi (हिन्दी)", "bn": "Bengali (বাংলা)"}.get(language.lower(), "English")
    recent_turns = "\n".join(f"{m.get('role', 'user').upper()}: {m.get('content', '')[:200]}" for m in (history or [])[-4:])

    prompt = f"""You are CricPulse AI, an expert cricket analyst. Respond strictly in {lang_name}.
CRITICAL INTEGRITY RULES:
1. Cite ONLY the verified backend tool numbers provided below. NEVER invent scores, overs, or career records.
2. If is_demo is true on the match, mention clearly that this fixture is a DEMO MATCH.
3. Never claim win probabilities are guaranteed.

Verified Match & Analytics Tool Output:
{json.dumps(match_ctx, ensure_ascii=False)}

Verified Player Statistics Tool Output:
{json.dumps(players_ctx, ensure_ascii=False)}

Verified Tournament Standings Tool Output:
{json.dumps(tournaments_ctx[:2], ensure_ascii=False)}

Verified DLS Reference Calculation:
{json.dumps(dls_sample, ensure_ascii=False)}

Recent Chat Context:
{recent_turns}

User Question: {question}

Write a crisp, insightful Markdown answer (under 200 words) in {lang_name}."""

    reply_text: str | None = None
    provider_used = "deterministic-cricket-synthesizer"
    pref = settings.ai_provider.lower().strip()

    try:
        if pref in {"auto", "bedrock"} and settings.bedrock_enabled:
            reply_text, prov = await asyncio.to_thread(_call_bedrock_sync, prompt)
            if reply_text and prov:
                provider_used = prov
        if reply_text is None and pref in {"auto", "openai"} and settings.openai_api_key.strip():
            reply_text, prov = await _call_openai_compatible(prompt)
            if reply_text and prov:
                provider_used = prov
        if reply_text is None and pref in {"auto", "gemini"} and settings.gemini_api_key.strip():
            reply_text, prov = await _call_gemini(prompt)
            if reply_text and prov:
                provider_used = prov
    except Exception:
        reply_text = None

    if not reply_text:
        reply_text = _deterministic_multilingual_reply(
            question=question,
            language=language,
            match_ctx=match_ctx,
            players_ctx=players_ctx,
            tournaments_ctx=tournaments_ctx,
            dls_sample=dls_sample,
        )

    return {
        "reply": reply_text,
        "provider_used": provider_used,
        "language": language,
        "tools_invoked": tools_invoked,
        "verified_match_snapshot": {
            "match_id": match_ctx.get("match_id"),
            "title": match_ctx.get("title"),
            "is_demo": match_ctx.get("is_demo", True),
            "crr": match_ctx.get("current_run_rate"),
            "rrr": match_ctx.get("required_run_rate"),
            "win_probability": match_ctx.get("win_probability"),
        },
        "llm_configured": bool(
            settings.gemini_api_key.strip() or settings.openai_api_key.strip() or settings.bedrock_enabled
        ),
    }
