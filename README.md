# CricPulse AI 🏏

> **"Every Ball. Every Insight. Every Possibility."**

**CricPulse AI** is a full-stack, AI-first cricket intelligence platform built for Web (`Next.js 14`), Mobile (`Flutter` Android & iOS), and Admin (`RBAC Console`), powered by `FastAPI`, `PostgreSQL / Supabase`, a deterministic `Python Cricket Analytics & Win-Probability Engine`, and a tool-grounded multilingual `AI Cricket Assistant` supporting **English**, **Hindi (हिन्दी)**, and **Bengali (বাংলা)**.

---

## Key Capabilities

1. **Dynamic Home Dashboard:** Live match ticker, featured/upcoming/completed fixtures, IPL & ICC tournament hubs, trending players, editorial news, favorite teams personalization, and global search.
2. **6-Tab Live Match Centre:** Real-time WebSocket updates (`/ws/matches/{id}`), `Overview`, `Scorecard` (batting, bowling, extras, FOW, partnerships), `Commentary` (ball-by-ball with EN/HI/BN support & filters), `Analytics` (Manhattan/Worm run progression, CRR/RRR, win probability, momentum), `Playing XI`, and `Match Info`.
3. **Pluggable `CricketDataProvider` Architecture:** Clean adapter pattern supporting **CricAPI** (100 hits/day free), **Sportmonks**, **EntitySport**, and a transparent **`DEMO MODE`** with explicit `DEMO MATCH` badges whenever no live API key is configured (zero scraping, zero fake live claims).
4. **Deterministic Cricket Analytics & Win Probability:** Python engine calculating CRR, RRR, projected totals, DLS par scores, extras/super-over edge cases, head-to-head & venue splits, Player Comparison engine, and format-specific (`T20`, `ODI`, `Test`) calibrated logistic win-probability estimation with factor attribution & uncertainty bands.
5. **Tool-Grounded AI Cricket Assistant:** Provider-independent LLM layer (`Gemini Free Tier`, `OpenAI-compatible`, `AWS Bedrock`, and `Deterministic Tool Synthesizer`) that invokes verified backend tools before generating answers in English, Hindi, or Bengali.
6. **Personalization, Notifications, Subscriptions & Admin Console:** JWT + Supabase Auth, guest browsing, favorites, Dark/Light/System theme switcher, in-app + Web Notification API alerts, modular `FREE` / `PRO` / `ELITE` entitlements, and a role-protected Admin Dashboard with audit logs.

---

## Monorepo Structure

```text
cricpulse-ai/
├── apps/
│   ├── web/            # Next.js 14 + TypeScript + Tailwind + Recharts + Lucide
│   ├── admin/          # Standalone Admin Console launcher & RBAC portal docs
│   └── mobile/         # Flutter (Dart) Android & iOS application
├── backend/            # FastAPI + SQLAlchemy 2.0 + Analytics + AI + Providers + Pytest
├── database/           # PostgreSQL / Supabase SQL migrations & seeds
├── docs/               # Architecture, API, Database & Deployment guides
├── infrastructure/     # Dockerfiles, docker-compose.yml, render.yaml, vercel.json
└── scripts/            # Local development & verification scripts
```

---

## Quick Local Start ($0 Cost)

### 1. Backend (`http://localhost:8010`)
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\pip install -r requirements.txt
# Linux/macOS: .venv/bin/pip install -r requirements.txt
.venv/Scripts/python -m uvicorn app.main:app --reload --port 8010
```

### 2. Web & Admin Frontend (`http://localhost:3000`)
```bash
cd apps/web
npm install
npm run dev
```

### 3. Flutter Mobile (`Android & iOS`)
```bash
cd apps/mobile
flutter pub get
flutter run --dart-define=API_BASE_URL=http://10.0.2.2:8010
```

See `docs/architecture/DEPLOYMENT.md` for step-by-step **Vercel + Render + Supabase** free-tier deployment instructions.
