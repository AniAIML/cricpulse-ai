-- ============================================================================
-- CricPulse AI — Supabase / PostgreSQL Relational Schema Migration (0001)
-- 19 UUID Tables with Foreign Keys, Uniqueness Constraints, and Indexes
-- ============================================================================

CREATE EXTENSION IF NOT EXISTS "pgcrypto";

CREATE TABLE IF NOT EXISTS users (
    id VARCHAR(36) PRIMARY KEY,
    email VARCHAR(255) NOT NULL UNIQUE,
    username VARCHAR(80) NOT NULL UNIQUE,
    full_name VARCHAR(140) NOT NULL DEFAULT '',
    password_hash VARCHAR(255) NOT NULL,
    supabase_uid VARCHAR(128) UNIQUE,
    role VARCHAR(20) NOT NULL DEFAULT 'USER',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_users_role ON users(role);

CREATE TABLE IF NOT EXISTS user_preferences (
    id VARCHAR(36) PRIMARY KEY,
    user_id VARCHAR(36) NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    preferred_language VARCHAR(10) NOT NULL DEFAULT 'en',
    theme VARCHAR(16) NOT NULL DEFAULT 'dark',
    favorite_team_ids TEXT NOT NULL DEFAULT '[]',
    favorite_player_ids TEXT NOT NULL DEFAULT '[]',
    favorite_tournament_ids TEXT NOT NULL DEFAULT '[]',
    notify_match_start BOOLEAN NOT NULL DEFAULT TRUE,
    notify_toss BOOLEAN NOT NULL DEFAULT TRUE,
    notify_wickets BOOLEAN NOT NULL DEFAULT TRUE,
    notify_milestones BOOLEAN NOT NULL DEFAULT TRUE,
    notify_innings_break BOOLEAN NOT NULL DEFAULT TRUE,
    notify_result BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS teams (
    id VARCHAR(36) PRIMARY KEY,
    code VARCHAR(12) NOT NULL UNIQUE,
    name VARCHAR(120) NOT NULL,
    short_name VARCHAR(24) NOT NULL,
    team_type VARCHAR(24) NOT NULL DEFAULT 'INTERNATIONAL',
    country VARCHAR(80) NOT NULL DEFAULT 'India',
    logo_url VARCHAR(500) NOT NULL DEFAULT '',
    primary_color VARCHAR(16) NOT NULL DEFAULT '#0EA5E9',
    secondary_color VARCHAR(16) NOT NULL DEFAULT '#10B981',
    home_ground VARCHAR(160) NOT NULL DEFAULT '',
    captain_name VARCHAR(120) NOT NULL DEFAULT '',
    coach_name VARCHAR(120) NOT NULL DEFAULT '',
    icc_ranking_t20 INTEGER,
    icc_ranking_odi INTEGER,
    icc_ranking_test INTEGER,
    titles_won INTEGER NOT NULL DEFAULT 0,
    recent_results_json TEXT NOT NULL DEFAULT '[]',
    historical_summary_json TEXT NOT NULL DEFAULT '{}',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_teams_type ON teams(team_type);

CREATE TABLE IF NOT EXISTS players (
    id VARCHAR(36) PRIMARY KEY,
    slug VARCHAR(120) NOT NULL UNIQUE,
    full_name VARCHAR(140) NOT NULL,
    short_name VARCHAR(80) NOT NULL,
    country VARCHAR(80) NOT NULL,
    team_id VARCHAR(36) REFERENCES teams(id) ON DELETE SET NULL,
    ipl_team_id VARCHAR(36) REFERENCES teams(id) ON DELETE SET NULL,
    playing_role VARCHAR(40) NOT NULL,
    batting_style VARCHAR(60) NOT NULL,
    bowling_style VARCHAR(80) NOT NULL,
    jersey_number INTEGER,
    avatar_url VARCHAR(500) NOT NULL DEFAULT '',
    bio TEXT NOT NULL DEFAULT '',
    career_records_json TEXT NOT NULL DEFAULT '[]',
    recent_performances_json TEXT NOT NULL DEFAULT '[]',
    is_popular BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_players_country ON players(country);
CREATE INDEX IF NOT EXISTS ix_players_role ON players(playing_role);

CREATE TABLE IF NOT EXISTS tournaments (
    id VARCHAR(36) PRIMARY KEY,
    slug VARCHAR(120) NOT NULL UNIQUE,
    name VARCHAR(160) NOT NULL,
    short_name VARCHAR(40) NOT NULL,
    category VARCHAR(32) NOT NULL,
    format VARCHAR(16) NOT NULL,
    season VARCHAR(32) NOT NULL,
    host_country VARCHAR(80) NOT NULL DEFAULT 'India',
    status VARCHAR(24) NOT NULL DEFAULT 'LIVE',
    banner_color VARCHAR(16) NOT NULL DEFAULT '#0EA5E9',
    standings_json TEXT NOT NULL DEFAULT '[]',
    top_run_scorers_json TEXT NOT NULL DEFAULT '[]',
    top_wicket_takers_json TEXT NOT NULL DEFAULT '[]',
    qualification_notes TEXT NOT NULL DEFAULT '',
    stats_summary_json TEXT NOT NULL DEFAULT '{}',
    is_demo BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_tournaments_category ON tournaments(category);

CREATE TABLE IF NOT EXISTS matches (
    id VARCHAR(36) PRIMARY KEY,
    slug VARCHAR(160) NOT NULL UNIQUE,
    tournament_id VARCHAR(36) NOT NULL REFERENCES tournaments(id) ON DELETE CASCADE,
    home_team_id VARCHAR(36) NOT NULL REFERENCES teams(id),
    away_team_id VARCHAR(36) NOT NULL REFERENCES teams(id),
    match_number VARCHAR(40) NOT NULL DEFAULT '',
    format VARCHAR(16) NOT NULL,
    status VARCHAR(24) NOT NULL,
    venue VARCHAR(160) NOT NULL,
    city VARCHAR(80) NOT NULL,
    country VARCHAR(80) NOT NULL DEFAULT 'India',
    start_time TIMESTAMPTZ NOT NULL,
    toss_winner_team_id VARCHAR(36) REFERENCES teams(id),
    toss_decision VARCHAR(16) NOT NULL DEFAULT '',
    toss_text VARCHAR(255) NOT NULL DEFAULT '',
    status_text VARCHAR(255) NOT NULL DEFAULT '',
    current_innings INTEGER NOT NULL DEFAULT 1,
    target_runs INTEGER,
    max_overs INTEGER NOT NULL DEFAULT 20,
    dls_applied BOOLEAN NOT NULL DEFAULT FALSE,
    dls_revised_target INTEGER,
    dls_revised_overs DOUBLE PRECISION,
    is_super_over BOOLEAN NOT NULL DEFAULT FALSE,
    pitch_report TEXT NOT NULL DEFAULT '',
    weather_summary VARCHAR(140) NOT NULL DEFAULT 'Clear, 29°C, Humidity 58%',
    umpires VARCHAR(200) NOT NULL DEFAULT '',
    referee VARCHAR(120) NOT NULL DEFAULT '',
    playing_xi_json TEXT NOT NULL DEFAULT '{}',
    venue_stats_json TEXT NOT NULL DEFAULT '{}',
    h2h_summary_json TEXT NOT NULL DEFAULT '{}',
    is_featured BOOLEAN NOT NULL DEFAULT FALSE,
    is_demo BOOLEAN NOT NULL DEFAULT TRUE,
    provider_source VARCHAR(32) NOT NULL DEFAULT 'demo',
    external_match_id VARCHAR(120),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_matches_status ON matches(status);
CREATE INDEX IF NOT EXISTS ix_matches_tournament ON matches(tournament_id);

CREATE TABLE IF NOT EXISTS innings (
    id VARCHAR(36) PRIMARY KEY,
    match_id VARCHAR(36) NOT NULL REFERENCES matches(id) ON DELETE CASCADE,
    innings_number INTEGER NOT NULL,
    batting_team_id VARCHAR(36) NOT NULL REFERENCES teams(id),
    bowling_team_id VARCHAR(36) NOT NULL REFERENCES teams(id),
    runs INTEGER NOT NULL DEFAULT 0,
    wickets INTEGER NOT NULL DEFAULT 0,
    legal_balls INTEGER NOT NULL DEFAULT 0,
    overs_display VARCHAR(16) NOT NULL DEFAULT '0.0',
    extras_total INTEGER NOT NULL DEFAULT 0,
    wides INTEGER NOT NULL DEFAULT 0,
    no_balls INTEGER NOT NULL DEFAULT 0,
    byes INTEGER NOT NULL DEFAULT 0,
    leg_byes INTEGER NOT NULL DEFAULT 0,
    penalties INTEGER NOT NULL DEFAULT 0,
    is_completed BOOLEAN NOT NULL DEFAULT FALSE,
    is_super_over BOOLEAN NOT NULL DEFAULT FALSE,
    fow_json TEXT NOT NULL DEFAULT '[]',
    partnerships_json TEXT NOT NULL DEFAULT '[]',
    over_progression_json TEXT NOT NULL DEFAULT '[]',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_match_innings UNIQUE (match_id, innings_number)
);

CREATE TABLE IF NOT EXISTS deliveries (
    id VARCHAR(36) PRIMARY KEY,
    match_id VARCHAR(36) NOT NULL REFERENCES matches(id) ON DELETE CASCADE,
    innings_id VARCHAR(36) NOT NULL REFERENCES innings(id) ON DELETE CASCADE,
    seq_number INTEGER NOT NULL,
    over_number INTEGER NOT NULL,
    ball_in_over INTEGER NOT NULL,
    overs_label VARCHAR(12) NOT NULL,
    batter_name VARCHAR(120) NOT NULL,
    non_striker_name VARCHAR(120) NOT NULL DEFAULT '',
    bowler_name VARCHAR(120) NOT NULL,
    runs_batter INTEGER NOT NULL DEFAULT 0,
    runs_extras INTEGER NOT NULL DEFAULT 0,
    runs_total INTEGER NOT NULL DEFAULT 0,
    extra_type VARCHAR(16),
    is_boundary_four BOOLEAN NOT NULL DEFAULT FALSE,
    is_boundary_six BOOLEAN NOT NULL DEFAULT FALSE,
    is_wicket BOOLEAN NOT NULL DEFAULT FALSE,
    wicket_type VARCHAR(32),
    dismissed_player_name VARCHAR(120),
    is_super_over BOOLEAN NOT NULL DEFAULT FALSE,
    commentary_en TEXT NOT NULL,
    commentary_hi TEXT NOT NULL DEFAULT '',
    commentary_bn TEXT NOT NULL DEFAULT '',
    win_prob_home DOUBLE PRECISION NOT NULL DEFAULT 50.0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_deliveries_match_seq ON deliveries(match_id, seq_number DESC);

CREATE TABLE IF NOT EXISTS scorecards (
    id VARCHAR(36) PRIMARY KEY,
    match_id VARCHAR(36) NOT NULL UNIQUE REFERENCES matches(id) ON DELETE CASCADE,
    player_of_the_match VARCHAR(120) NOT NULL DEFAULT '',
    summary_en TEXT NOT NULL DEFAULT '',
    summary_hi TEXT NOT NULL DEFAULT '',
    summary_bn TEXT NOT NULL DEFAULT '',
    key_moments_json TEXT NOT NULL DEFAULT '[]',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS batting_statistics (
    id VARCHAR(36) PRIMARY KEY,
    innings_id VARCHAR(36) NOT NULL REFERENCES innings(id) ON DELETE CASCADE,
    player_id VARCHAR(36) REFERENCES players(id) ON DELETE SET NULL,
    player_name VARCHAR(120) NOT NULL,
    batting_order INTEGER NOT NULL,
    runs INTEGER NOT NULL DEFAULT 0,
    balls INTEGER NOT NULL DEFAULT 0,
    fours INTEGER NOT NULL DEFAULT 0,
    sixes INTEGER NOT NULL DEFAULT 0,
    strike_rate DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    dismissal_text VARCHAR(160) NOT NULL DEFAULT 'not out',
    is_not_out BOOLEAN NOT NULL DEFAULT TRUE,
    at_crease BOOLEAN NOT NULL DEFAULT FALSE,
    is_on_strike BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_batting_innings ON batting_statistics(innings_id, batting_order);

CREATE TABLE IF NOT EXISTS bowling_statistics (
    id VARCHAR(36) PRIMARY KEY,
    innings_id VARCHAR(36) NOT NULL REFERENCES innings(id) ON DELETE CASCADE,
    player_id VARCHAR(36) REFERENCES players(id) ON DELETE SET NULL,
    player_name VARCHAR(120) NOT NULL,
    bowling_order INTEGER NOT NULL,
    overs_label VARCHAR(12) NOT NULL DEFAULT '0.0',
    legal_balls INTEGER NOT NULL DEFAULT 0,
    maidens INTEGER NOT NULL DEFAULT 0,
    runs_conceded INTEGER NOT NULL DEFAULT 0,
    wickets INTEGER NOT NULL DEFAULT 0,
    wides INTEGER NOT NULL DEFAULT 0,
    no_balls INTEGER NOT NULL DEFAULT 0,
    economy DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    is_current_bowler BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_bowling_innings ON bowling_statistics(innings_id, bowling_order);

CREATE TABLE IF NOT EXISTS player_statistics (
    id VARCHAR(36) PRIMARY KEY,
    player_id VARCHAR(36) NOT NULL REFERENCES players(id) ON DELETE CASCADE,
    format VARCHAR(16) NOT NULL,
    matches INTEGER NOT NULL DEFAULT 0,
    innings_batted INTEGER NOT NULL DEFAULT 0,
    runs INTEGER NOT NULL DEFAULT 0,
    highest_score VARCHAR(16) NOT NULL DEFAULT '0',
    batting_average DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    strike_rate DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    hundreds INTEGER NOT NULL DEFAULT 0,
    fifties INTEGER NOT NULL DEFAULT 0,
    fours INTEGER NOT NULL DEFAULT 0,
    sixes INTEGER NOT NULL DEFAULT 0,
    wickets INTEGER NOT NULL DEFAULT 0,
    best_bowling VARCHAR(16) NOT NULL DEFAULT '-',
    bowling_average DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    economy DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    five_wicket_hauls INTEGER NOT NULL DEFAULT 0,
    catches INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_player_stat_format UNIQUE (player_id, format)
);

CREATE TABLE IF NOT EXISTS predictions (
    id VARCHAR(36) PRIMARY KEY,
    match_id VARCHAR(36) NOT NULL UNIQUE REFERENCES matches(id) ON DELETE CASCADE,
    home_win_prob DOUBLE PRECISION NOT NULL,
    away_win_prob DOUBLE PRECISION NOT NULL,
    tie_or_draw_prob DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    projected_score_low INTEGER NOT NULL DEFAULT 0,
    projected_score_mid INTEGER NOT NULL DEFAULT 0,
    projected_score_high INTEGER NOT NULL DEFAULT 0,
    momentum_label VARCHAR(80) NOT NULL DEFAULT 'Balanced',
    uncertainty_margin DOUBLE PRECISION NOT NULL DEFAULT 6.5,
    model_type VARCHAR(64) NOT NULL,
    model_version VARCHAR(32) NOT NULL,
    factors_json TEXT NOT NULL DEFAULT '[]',
    disclaimer TEXT NOT NULL DEFAULT 'Analytical statistical estimate for informational fans; not a guaranteed outcome.',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS ai_conversations (
    id VARCHAR(36) PRIMARY KEY,
    user_id VARCHAR(36) REFERENCES users(id) ON DELETE SET NULL,
    match_id VARCHAR(36) REFERENCES matches(id) ON DELETE SET NULL,
    title VARCHAR(160) NOT NULL,
    language VARCHAR(10) NOT NULL DEFAULT 'en',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_ai_conv_user ON ai_conversations(user_id);

CREATE TABLE IF NOT EXISTS ai_messages (
    id VARCHAR(36) PRIMARY KEY,
    conversation_id VARCHAR(36) NOT NULL REFERENCES ai_conversations(id) ON DELETE CASCADE,
    role VARCHAR(16) NOT NULL,
    content TEXT NOT NULL,
    provider_used VARCHAR(64) NOT NULL DEFAULT 'deterministic',
    tools_used_json TEXT NOT NULL DEFAULT '[]',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_ai_msg_conv ON ai_messages(conversation_id, created_at);

CREATE TABLE IF NOT EXISTS notifications (
    id VARCHAR(36) PRIMARY KEY,
    user_id VARCHAR(36) REFERENCES users(id) ON DELETE CASCADE,
    match_id VARCHAR(36) REFERENCES matches(id) ON DELETE CASCADE,
    event_type VARCHAR(32) NOT NULL,
    title VARCHAR(160) NOT NULL,
    body TEXT NOT NULL,
    is_read BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_notifications_user ON notifications(user_id, is_read);

CREATE TABLE IF NOT EXISTS subscriptions (
    id VARCHAR(36) PRIMARY KEY,
    user_id VARCHAR(36) NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    tier VARCHAR(16) NOT NULL DEFAULT 'FREE',
    status VARCHAR(16) NOT NULL DEFAULT 'ACTIVE',
    ai_daily_limit INTEGER NOT NULL DEFAULT 15,
    ai_used_today INTEGER NOT NULL DEFAULT 0,
    ad_free BOOLEAN NOT NULL DEFAULT FALSE,
    advanced_analytics BOOLEAN NOT NULL DEFAULT FALSE,
    renews_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS provider_configurations (
    id VARCHAR(36) PRIMARY KEY,
    provider_name VARCHAR(40) NOT NULL UNIQUE,
    display_name VARCHAR(80) NOT NULL,
    is_enabled BOOLEAN NOT NULL DEFAULT FALSE,
    is_configured BOOLEAN NOT NULL DEFAULT FALSE,
    priority INTEGER NOT NULL DEFAULT 10,
    daily_quota INTEGER NOT NULL DEFAULT 100,
    requests_today INTEGER NOT NULL DEFAULT 0,
    health_status VARCHAR(24) NOT NULL DEFAULT 'STANDBY',
    last_latency_ms DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    last_error TEXT NOT NULL DEFAULT '',
    last_checked_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS audit_logs (
    id VARCHAR(36) PRIMARY KEY,
    actor_user_id VARCHAR(36) REFERENCES users(id) ON DELETE SET NULL,
    actor_email VARCHAR(255) NOT NULL DEFAULT 'system',
    action VARCHAR(80) NOT NULL,
    resource_type VARCHAR(60) NOT NULL,
    resource_id VARCHAR(80) NOT NULL DEFAULT '',
    details_json TEXT NOT NULL DEFAULT '{}',
    ip_address VARCHAR(64) NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_audit_created ON audit_logs(created_at DESC);
