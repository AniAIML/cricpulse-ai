from __future__ import annotations

from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.router import router as api_v1_router
from app.core.config import settings
from app.core.database import Base, SessionLocal, engine
import app.models  # noqa: F401
from app.models.entities import Match
from app.services.seed_service import seed_initial_data
from app.services.serializers import serialize_match_analytics, serialize_match_detail
from app.websocket.hub import ws_hub


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_initial_data(db)
    yield


app = FastAPI(
    title="CricPulse AI — Cricket Intelligence & Analytics API",
    description="Every Ball. Every Insight. Every Possibility.",
    version="1.0.0",
    lifespan=lifespan,
)

origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"status": "error", "detail": f"Internal server error: {str(exc)[:240]}"},
    )


app.include_router(api_v1_router)


@app.websocket("/ws/matches/{match_id}")
async def match_live_websocket(websocket: WebSocket, match_id: str):
    await ws_hub.connect(match_id, websocket)
    try:
        with SessionLocal() as db:
            m = db.query(Match).filter((Match.id == match_id) | (Match.slug == match_id)).first()
            if m:
                await websocket.send_json(
                    {
                        "type": "MATCH_SNAPSHOT",
                        "is_demo": m.is_demo,
                        "overview": serialize_match_detail(db, m),
                        "analytics": serialize_match_analytics(db, m),
                    }
                )
            else:
                await websocket.send_json({"type": "ERROR", "detail": "Match not found"})
        while True:
            msg = await websocket.receive_text()
            if msg.strip().lower() == "ping":
                await websocket.send_json({"type": "PONG"})
    except WebSocketDisconnect:
        ws_hub.disconnect(match_id, websocket)
    except Exception:
        ws_hub.disconnect(match_id, websocket)
