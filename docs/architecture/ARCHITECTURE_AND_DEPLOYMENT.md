# CricPulse AI — Architecture, API & Database Documentation

## 1. Core Architectural Principles
1. **Zero Paid Lock-In:** Runs out of the box with `$0` monthly cost using SQLite/PostgreSQL, in-memory TTL caching, `DemoCricketProvider` (or CricAPI free 100 hits/day), and a deterministic AI fallback (upgrading seamlessly to Gemini Free Tier, OpenAI-compatible APIs, or AWS Bedrock when credentials exist).
2. **Data Integrity & Legal Compliance:** Zero scraping of Cricbuzz or ESPNcricinfo. Every non-API sample fixture carries `is_demo: true` and renders a prominent `DEMO MATCH` pill in Web and Mobile UIs.
3. **Tool-Grounded AI:** `backend/app/ai/assistant.py` executes deterministic Python tools (`get_live_match_context`, `compare_players_tool`, `calculate_win_probability_tool`, `get_tournament_table_tool`, `explain_cricket_rule_dls_tool`) and injects only verified numbers into the LLM or multilingual synthesizer (`en`, `hi`, `bn`).

## 2. REST API v1 & WebSocket Endpoints (`/api/v1`)
- `GET /api/v1/health` — System, DB, cache, cricket provider, and AI provider status
- `GET /api/v1/home` — Consolidated dynamic Home Dashboard payload (live, featured, upcoming, completed, tournaments, popular players, news, AI spotlight)
- `GET /api/v1/matches`, `/matches/live`, `/matches/upcoming`, `/matches/completed`
- `GET /api/v1/matches/{id}`, `/matches/{id}/scorecard`, `/matches/{id}/commentary`, `/matches/{id}/analytics`
- `WS /ws/matches/{id}` — Real-time match snapshot & ball-event push channel
- `GET /api/v1/players`, `GET /api/v1/players/{id}`, `POST /api/v1/players/compare`
- `GET /api/v1/teams`, `GET /api/v1/teams/{id}`, `POST /api/v1/teams/compare`
- `GET /api/v1/tournaments`, `GET /api/v1/tournaments/{id}`
- `POST /api/v1/analytics/dls` — Interactive Duckworth-Lewis-Stern par/revised target calculator
- `POST /api/v1/ai/chat`, `POST /api/v1/ai/match-analysis`, `GET /api/v1/ai/conversations`
- `GET /api/v1/news`, `GET /api/v1/search?q=...`
- `POST /api/v1/auth/register`, `/auth/login`, `/auth/forgot-password`, `GET /auth/me`, `PUT /auth/preferences`
- `GET /api/v1/notifications`, `POST /api/v1/notifications/{id}/read`, `GET /api/v1/subscriptions/plans`
- `GET /api/v1/admin/overview`, `/admin/providers`, `/admin/users`, `/admin/audit-logs`, `POST /admin/news`, `PUT /admin/users/{id}/role`

## 3. Low-Cost Cloud Deployment Guide
- **Database (Supabase Free Tier):** Create a free project at `supabase.com`, open the SQL Editor, run `database/migrations/0001_cricpulse_schema.sql`, and copy the Transaction Pooler `DATABASE_URL` + `SUPABASE_JWT_SECRET`.
- **Backend (Render Free Web Service):** Connect GitHub repo using `infrastructure/docker/render.yaml` (`rootDir: backend`), paste `DATABASE_URL`, `JWT_SECRET_KEY`, and optional `CRICAPI_KEY` / `GEMINI_API_KEY`.
- **Web (Vercel Hobby Free Tier):** Import GitHub repo on Vercel with Root Directory `apps/web` and set `NEXT_PUBLIC_API_URL` to your Render backend URL.
- **Mobile (Flutter Android & iOS):** Run `flutter build apk --release --dart-define=API_BASE_URL=https://your-api` and `flutter build appbundle --release` (or trigger `.github/workflows/ci-and-apk.yml`).
