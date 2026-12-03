from __future__ import annotations

from datetime import datetime, timezone
import uuid
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


def new_uuid() -> str:
    return str(uuid.uuid4())


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    username: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(140), default="")
    password_hash: Mapped[str] = mapped_column(String(255))
    supabase_uid: Mapped[str | None] = mapped_column(String(128), unique=True, nullable=True)
    role: Mapped[str] = mapped_column(String(20), default="USER", index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)


class UserPreference(Base):
    __tablename__ = "user_preferences"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    preferred_language: Mapped[str] = mapped_column(String(10), default="en")
    theme: Mapped[str] = mapped_column(String(16), default="dark")
    favorite_team_ids: Mapped[str] = mapped_column(Text, default="[]")
    favorite_player_ids: Mapped[str] = mapped_column(Text, default="[]")
    favorite_tournament_ids: Mapped[str] = mapped_column(Text, default="[]")
    notify_match_start: Mapped[bool] = mapped_column(Boolean, default=True)
    notify_toss: Mapped[bool] = mapped_column(Boolean, default=True)
    notify_wickets: Mapped[bool] = mapped_column(Boolean, default=True)
    notify_milestones: Mapped[bool] = mapped_column(Boolean, default=True)
    notify_innings_break: Mapped[bool] = mapped_column(Boolean, default=True)
    notify_result: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)


class Team(Base):
    __tablename__ = "teams"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    code: Mapped[str] = mapped_column(String(12), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(120))
    short_name: Mapped[str] = mapped_column(String(24))
    team_type: Mapped[str] = mapped_column(String(24), default="INTERNATIONAL", index=True)
    country: Mapped[str] = mapped_column(String(80), default="India")
    logo_url: Mapped[str] = mapped_column(String(500), default="")
    primary_color: Mapped[str] = mapped_column(String(16), default="#0EA5E9")
    secondary_color: Mapped[str] = mapped_column(String(16), default="#10B981")
    home_ground: Mapped[str] = mapped_column(String(160), default="")
    captain_name: Mapped[str] = mapped_column(String(120), default="")
    coach_name: Mapped[str] = mapped_column(String(120), default="")
    icc_ranking_t20: Mapped[int | None] = mapped_column(Integer, nullable=True)
    icc_ranking_odi: Mapped[int | None] = mapped_column(Integer, nullable=True)
    icc_ranking_test: Mapped[int | None] = mapped_column(Integer, nullable=True)
    titles_won: Mapped[int] = mapped_column(Integer, default=0)
    recent_results_json: Mapped[str] = mapped_column(Text, default="[]")
    historical_summary_json: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)


class Player(Base):
    __tablename__ = "players"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    slug: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(140), index=True)
    short_name: Mapped[str] = mapped_column(String(80))
    country: Mapped[str] = mapped_column(String(80), index=True)
    team_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("teams.id"), nullable=True)
    ipl_team_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("teams.id"), nullable=True)
    playing_role: Mapped[str] = mapped_column(String(40), index=True)
    batting_style: Mapped[str] = mapped_column(String(60))
    bowling_style: Mapped[str] = mapped_column(String(80))
    jersey_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    avatar_url: Mapped[str] = mapped_column(String(500), default="")
    bio: Mapped[str] = mapped_column(Text, default="")
    career_records_json: Mapped[str] = mapped_column(Text, default="[]")
    recent_performances_json: Mapped[str] = mapped_column(Text, default="[]")
    is_popular: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)


class Tournament(Base):
    __tablename__ = "tournaments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    slug: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(160))
    short_name: Mapped[str] = mapped_column(String(40))
    category: Mapped[str] = mapped_column(String(32), index=True)
    format: Mapped[str] = mapped_column(String(16))
    season: Mapped[str] = mapped_column(String(32))
    host_country: Mapped[str] = mapped_column(String(80), default="India")
    status: Mapped[str] = mapped_column(String(24), default="LIVE")
    banner_color: Mapped[str] = mapped_column(String(16), default="#0EA5E9")
    standings_json: Mapped[str] = mapped_column(Text, default="[]")
    top_run_scorers_json: Mapped[str] = mapped_column(Text, default="[]")
    top_wicket_takers_json: Mapped[str] = mapped_column(Text, default="[]")
    qualification_notes: Mapped[str] = mapped_column(Text, default="")
    stats_summary_json: Mapped[str] = mapped_column(Text, default="{}")
    is_demo: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)


class Match(Base):
    __tablename__ = "matches"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    slug: Mapped[str] = mapped_column(String(160), unique=True, index=True)
    tournament_id: Mapped[str] = mapped_column(String(36), ForeignKey("tournaments.id"), index=True)
    home_team_id: Mapped[str] = mapped_column(String(36), ForeignKey("teams.id"))
    away_team_id: Mapped[str] = mapped_column(String(36), ForeignKey("teams.id"))
    match_number: Mapped[str] = mapped_column(String(40), default="")
    format: Mapped[str] = mapped_column(String(16))
    status: Mapped[str] = mapped_column(String(24), index=True)
    venue: Mapped[str] = mapped_column(String(160))
    city: Mapped[str] = mapped_column(String(80))
    country: Mapped[str] = mapped_column(String(80), default="India")
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    toss_winner_team_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("teams.id"), nullable=True)
    toss_decision: Mapped[str] = mapped_column(String(16), default="")
    toss_text: Mapped[str] = mapped_column(String(255), default="")
    status_text: Mapped[str] = mapped_column(String(255), default="")
    current_innings: Mapped[int] = mapped_column(Integer, default=1)
    target_runs: Mapped[int | None] = mapped_column(Integer, nullable=True)
    max_overs: Mapped[int] = mapped_column(Integer, default=20)
    dls_applied: Mapped[bool] = mapped_column(Boolean, default=False)
    dls_revised_target: Mapped[int | None] = mapped_column(Integer, nullable=True)
    dls_revised_overs: Mapped[float | None] = mapped_column(Float, nullable=True)
    is_super_over: Mapped[bool] = mapped_column(Boolean, default=False)
    pitch_report: Mapped[str] = mapped_column(Text, default="")
    weather_summary: Mapped[str] = mapped_column(String(140), default="Clear, 29°C, Humidity 58%")
    umpires: Mapped[str] = mapped_column(String(200), default="")
    referee: Mapped[str] = mapped_column(String(120), default="")
    playing_xi_json: Mapped[str] = mapped_column(Text, default="{}")
    venue_stats_json: Mapped[str] = mapped_column(Text, default="{}")
    h2h_summary_json: Mapped[str] = mapped_column(Text, default="{}")
    is_featured: Mapped[bool] = mapped_column(Boolean, default=False)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=True)
    provider_source: Mapped[str] = mapped_column(String(32), default="demo")
    external_match_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)


class Innings(Base):
    __tablename__ = "innings"
    __table_args__ = (UniqueConstraint("match_id", "innings_number", name="uq_match_innings"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    match_id: Mapped[str] = mapped_column(String(36), ForeignKey("matches.id", ondelete="CASCADE"), index=True)
    innings_number: Mapped[int] = mapped_column(Integer)
    batting_team_id: Mapped[str] = mapped_column(String(36), ForeignKey("teams.id"))
    bowling_team_id: Mapped[str] = mapped_column(String(36), ForeignKey("teams.id"))
    runs: Mapped[int] = mapped_column(Integer, default=0)
    wickets: Mapped[int] = mapped_column(Integer, default=0)
    legal_balls: Mapped[int] = mapped_column(Integer, default=0)
    overs_display: Mapped[str] = mapped_column(String(16), default="0.0")
    extras_total: Mapped[int] = mapped_column(Integer, default=0)
    wides: Mapped[int] = mapped_column(Integer, default=0)
    no_balls: Mapped[int] = mapped_column(Integer, default=0)
    byes: Mapped[int] = mapped_column(Integer, default=0)
    leg_byes: Mapped[int] = mapped_column(Integer, default=0)
    penalties: Mapped[int] = mapped_column(Integer, default=0)
    is_completed: Mapped[bool] = mapped_column(Boolean, default=False)
    is_super_over: Mapped[bool] = mapped_column(Boolean, default=False)
    fow_json: Mapped[str] = mapped_column(Text, default="[]")
    partnerships_json: Mapped[str] = mapped_column(Text, default="[]")
    over_progression_json: Mapped[str] = mapped_column(Text, default="[]")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)


class Delivery(Base):
    __tablename__ = "deliveries"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    match_id: Mapped[str] = mapped_column(String(36), ForeignKey("matches.id", ondelete="CASCADE"), index=True)
    innings_id: Mapped[str] = mapped_column(String(36), ForeignKey("innings.id", ondelete="CASCADE"), index=True)
    seq_number: Mapped[int] = mapped_column(Integer, index=True)
    over_number: Mapped[int] = mapped_column(Integer)
    ball_in_over: Mapped[int] = mapped_column(Integer)
    overs_label: Mapped[str] = mapped_column(String(12))
    batter_name: Mapped[str] = mapped_column(String(120))
    non_striker_name: Mapped[str] = mapped_column(String(120), default="")
    bowler_name: Mapped[str] = mapped_column(String(120))
    runs_batter: Mapped[int] = mapped_column(Integer, default=0)
    runs_extras: Mapped[int] = mapped_column(Integer, default=0)
    runs_total: Mapped[int] = mapped_column(Integer, default=0)
    extra_type: Mapped[str | None] = mapped_column(String(16), nullable=True)
    is_boundary_four: Mapped[bool] = mapped_column(Boolean, default=False)
    is_boundary_six: Mapped[bool] = mapped_column(Boolean, default=False)
    is_wicket: Mapped[bool] = mapped_column(Boolean, default=False)
    wicket_type: Mapped[str | None] = mapped_column(String(32), nullable=True)
    dismissed_player_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    is_super_over: Mapped[bool] = mapped_column(Boolean, default=False)
    commentary_en: Mapped[str] = mapped_column(Text)
    commentary_hi: Mapped[str] = mapped_column(Text, default="")
    commentary_bn: Mapped[str] = mapped_column(Text, default="")
    win_prob_home: Mapped[float] = mapped_column(Float, default=50.0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class Scorecard(Base):
    __tablename__ = "scorecards"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    match_id: Mapped[str] = mapped_column(String(36), ForeignKey("matches.id", ondelete="CASCADE"), unique=True)
    player_of_the_match: Mapped[str] = mapped_column(String(120), default="")
    summary_en: Mapped[str] = mapped_column(Text, default="")
    summary_hi: Mapped[str] = mapped_column(Text, default="")
    summary_bn: Mapped[str] = mapped_column(Text, default="")
    key_moments_json: Mapped[str] = mapped_column(Text, default="[]")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)


class BattingStatistic(Base):
    __tablename__ = "batting_statistics"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    innings_id: Mapped[str] = mapped_column(String(36), ForeignKey("innings.id", ondelete="CASCADE"), index=True)
    player_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("players.id"), nullable=True)
    player_name: Mapped[str] = mapped_column(String(120))
    batting_order: Mapped[int] = mapped_column(Integer)
    runs: Mapped[int] = mapped_column(Integer, default=0)
    balls: Mapped[int] = mapped_column(Integer, default=0)
    fours: Mapped[int] = mapped_column(Integer, default=0)
    sixes: Mapped[int] = mapped_column(Integer, default=0)
    strike_rate: Mapped[float] = mapped_column(Float, default=0.0)
    dismissal_text: Mapped[str] = mapped_column(String(160), default="not out")
    is_not_out: Mapped[bool] = mapped_column(Boolean, default=True)
    at_crease: Mapped[bool] = mapped_column(Boolean, default=False)
    is_on_strike: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)


class BowlingStatistic(Base):
    __tablename__ = "bowling_statistics"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    innings_id: Mapped[str] = mapped_column(String(36), ForeignKey("innings.id", ondelete="CASCADE"), index=True)
    player_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("players.id"), nullable=True)
    player_name: Mapped[str] = mapped_column(String(120))
    bowling_order: Mapped[int] = mapped_column(Integer)
    overs_label: Mapped[str] = mapped_column(String(12), default="0.0")
    legal_balls: Mapped[int] = mapped_column(Integer, default=0)
    maidens: Mapped[int] = mapped_column(Integer, default=0)
    runs_conceded: Mapped[int] = mapped_column(Integer, default=0)
    wickets: Mapped[int] = mapped_column(Integer, default=0)
    wides: Mapped[int] = mapped_column(Integer, default=0)
    no_balls: Mapped[int] = mapped_column(Integer, default=0)
    economy: Mapped[float] = mapped_column(Float, default=0.0)
    is_current_bowler: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)


class PlayerStatistic(Base):
    __tablename__ = "player_statistics"
    __table_args__ = (UniqueConstraint("player_id", "format", name="uq_player_stat_format"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    player_id: Mapped[str] = mapped_column(String(36), ForeignKey("players.id", ondelete="CASCADE"), index=True)
    format: Mapped[str] = mapped_column(String(16))
    matches: Mapped[int] = mapped_column(Integer, default=0)
    innings_batted: Mapped[int] = mapped_column(Integer, default=0)
    runs: Mapped[int] = mapped_column(Integer, default=0)
    highest_score: Mapped[str] = mapped_column(String(16), default="0")
    batting_average: Mapped[float] = mapped_column(Float, default=0.0)
    strike_rate: Mapped[float] = mapped_column(Float, default=0.0)
    hundreds: Mapped[int] = mapped_column(Integer, default=0)
    fifties: Mapped[int] = mapped_column(Integer, default=0)
    fours: Mapped[int] = mapped_column(Integer, default=0)
    sixes: Mapped[int] = mapped_column(Integer, default=0)
    wickets: Mapped[int] = mapped_column(Integer, default=0)
    best_bowling: Mapped[str] = mapped_column(String(16), default="-")
    bowling_average: Mapped[float] = mapped_column(Float, default=0.0)
    economy: Mapped[float] = mapped_column(Float, default=0.0)
    five_wicket_hauls: Mapped[int] = mapped_column(Integer, default=0)
    catches: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)


class Prediction(Base):
    __tablename__ = "predictions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    match_id: Mapped[str] = mapped_column(String(36), ForeignKey("matches.id", ondelete="CASCADE"), unique=True)
    home_win_prob: Mapped[float] = mapped_column(Float)
    away_win_prob: Mapped[float] = mapped_column(Float)
    tie_or_draw_prob: Mapped[float] = mapped_column(Float, default=0.0)
    projected_score_low: Mapped[int] = mapped_column(Integer, default=0)
    projected_score_mid: Mapped[int] = mapped_column(Integer, default=0)
    projected_score_high: Mapped[int] = mapped_column(Integer, default=0)
    momentum_label: Mapped[str] = mapped_column(String(80), default="Balanced")
    uncertainty_margin: Mapped[float] = mapped_column(Float, default=6.5)
    model_type: Mapped[str] = mapped_column(String(64))
    model_version: Mapped[str] = mapped_column(String(32))
    factors_json: Mapped[str] = mapped_column(Text, default="[]")
    disclaimer: Mapped[str] = mapped_column(
        Text,
        default="Analytical statistical estimate for informational fans; not a guaranteed outcome.",
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)


class AiConversation(Base):
    __tablename__ = "ai_conversations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True, index=True)
    match_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("matches.id"), nullable=True)
    title: Mapped[str] = mapped_column(String(160))
    language: Mapped[str] = mapped_column(String(10), default="en")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)


class AiMessage(Base):
    __tablename__ = "ai_messages"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    conversation_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("ai_conversations.id", ondelete="CASCADE"), index=True
    )
    role: Mapped[str] = mapped_column(String(16))
    content: Mapped[str] = mapped_column(Text)
    provider_used: Mapped[str] = mapped_column(String(64), default="deterministic")
    tools_used_json: Mapped[str] = mapped_column(Text, default="[]")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=True)
    match_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("matches.id", ondelete="CASCADE"), nullable=True)
    event_type: Mapped[str] = mapped_column(String(32), index=True)
    title: Mapped[str] = mapped_column(String(160))
    body: Mapped[str] = mapped_column(Text)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class Subscription(Base):
    __tablename__ = "subscriptions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    tier: Mapped[str] = mapped_column(String(16), default="FREE")
    status: Mapped[str] = mapped_column(String(16), default="ACTIVE")
    ai_daily_limit: Mapped[int] = mapped_column(Integer, default=15)
    ai_used_today: Mapped[int] = mapped_column(Integer, default=0)
    ad_free: Mapped[bool] = mapped_column(Boolean, default=False)
    advanced_analytics: Mapped[bool] = mapped_column(Boolean, default=False)
    renews_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)


class ProviderConfiguration(Base):
    __tablename__ = "provider_configurations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    provider_name: Mapped[str] = mapped_column(String(40), unique=True)
    display_name: Mapped[str] = mapped_column(String(80))
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    is_configured: Mapped[bool] = mapped_column(Boolean, default=False)
    priority: Mapped[int] = mapped_column(Integer, default=10)
    daily_quota: Mapped[int] = mapped_column(Integer, default=100)
    requests_today: Mapped[int] = mapped_column(Integer, default=0)
    health_status: Mapped[str] = mapped_column(String(24), default="STANDBY")
    last_latency_ms: Mapped[float] = mapped_column(Float, default=0.0)
    last_error: Mapped[str] = mapped_column(Text, default="")
    last_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    actor_user_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    actor_email: Mapped[str] = mapped_column(String(255), default="system")
    action: Mapped[str] = mapped_column(String(80), index=True)
    resource_type: Mapped[str] = mapped_column(String(60))
    resource_id: Mapped[str] = mapped_column(String(80), default="")
    details_json: Mapped[str] = mapped_column(Text, default="{}")
    ip_address: Mapped[str] = mapped_column(String(64), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, index=True)
