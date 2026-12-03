from __future__ import annotations

from abc import ABC, abstractmethod
import asyncio
import time
from typing import Any
import httpx

from app.core.cache import cache_manager
from app.core.config import settings


class CricketDataProvider(ABC):
    """
    Clean adapter interface for licensed cricket data providers.
    All external providers normalize into CricPulse's canonical match dictionary
    and NEVER scrape proprietary websites.
    """

    provider_id: str = "base"
    display_name: str = "Base Provider"
    is_demo: bool = False

    @abstractmethod
    def is_configured(self) -> bool:
        raise NotImplementedError

    @abstractmethod
    async def health_check(self) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    async def fetch_live_matches(self) -> list[dict[str, Any]]:
        raise NotImplementedError


async def _http_get_with_retry(
    url: str,
    *,
    params: dict[str, Any] | None = None,
    timeout_sec: float = 8.0,
    retries: int = 2,
) -> dict[str, Any]:
    last_exc: Exception | None = None
    for attempt in range(retries + 1):
        try:
            async with httpx.AsyncClient(timeout=timeout_sec) as client:
                resp = await client.get(url, params=params)
                resp.raise_for_status()
                return resp.json()
        except Exception as exc:
            last_exc = exc
            if attempt < retries:
                await asyncio.sleep(0.35 * (attempt + 1))
    raise RuntimeError(f"Provider request failed after {retries + 1} attempts: {last_exc}")


class CricApiProvider(CricketDataProvider):
    provider_id = "cricapi"
    display_name = "CricAPI (CricketData.org — 100 hits/day free)"
    is_demo = False

    def is_configured(self) -> bool:
        return bool(settings.cricapi_key.strip())

    async def health_check(self) -> dict[str, Any]:
        if not self.is_configured():
            return {"provider": self.provider_id, "status": "UNCONFIGURED", "latency_ms": 0.0}
        t0 = time.perf_counter()
        try:
            await _http_get_with_retry(
                f"{settings.cricapi_base_url}/currentMatches",
                params={"apikey": settings.cricapi_key, "offset": 0},
                timeout_sec=6.0,
                retries=1,
            )
            return {
                "provider": self.provider_id,
                "status": "HEALTHY",
                "latency_ms": round((time.perf_counter() - t0) * 1000, 1),
            }
        except Exception as exc:
            return {
                "provider": self.provider_id,
                "status": "DEGRADED",
                "latency_ms": round((time.perf_counter() - t0) * 1000, 1),
                "error": str(exc)[:180],
            }

    async def fetch_live_matches(self) -> list[dict[str, Any]]:
        cached = cache_manager.get("cricapi:currentMatches")
        if cached is not None:
            return cached
        allowed, _ = cache_manager.check_rate_limit("provider:cricapi", limit=95, window_seconds=86_400)
        if not allowed:
            raise RuntimeError("CricAPI daily free-tier rate limit (95 safety cap / 100 hits) reached.")

        raw = await _http_get_with_retry(
            f"{settings.cricapi_base_url}/currentMatches",
            params={"apikey": settings.cricapi_key, "offset": 0},
        )
        items = raw.get("data") or []
        normalized: list[dict[str, Any]] = []
        for m in items[:15]:
            teams = m.get("teams") or ["Team A", "Team B"]
            scores = m.get("score") or []
            normalized.append(
                {
                    "external_id": str(m.get("id", "")),
                    "name": m.get("name", f"{teams[0]} vs {teams[-1]}"),
                    "format": str(m.get("matchType", "t20")).upper(),
                    "status": "LIVE" if m.get("matchStarted") and not m.get("matchEnded") else (
                        "COMPLETED" if m.get("matchEnded") else "UPCOMING"
                    ),
                    "status_text": m.get("status", ""),
                    "venue": m.get("venue", "TBA"),
                    "home_team_name": teams[0] if len(teams) > 0 else "Home",
                    "away_team_name": teams[1] if len(teams) > 1 else "Away",
                    "scores_raw": scores,
                    "is_demo": False,
                    "provider_source": "cricapi",
                }
            )
        cache_manager.set("cricapi:currentMatches", normalized, ttl_seconds=90)
        return normalized


class SportmonksProvider(CricketDataProvider):
    provider_id = "sportmonks"
    display_name = "Sportmonks Cricket API v2.0"
    is_demo = False

    def is_configured(self) -> bool:
        return bool(settings.sportmonks_api_token.strip())

    async def health_check(self) -> dict[str, Any]:
        if not self.is_configured():
            return {"provider": self.provider_id, "status": "UNCONFIGURED", "latency_ms": 0.0}
        t0 = time.perf_counter()
        try:
            await _http_get_with_retry(
                f"{settings.sportmonks_base_url}/livescores",
                params={"api_token": settings.sportmonks_api_token},
                timeout_sec=6.0,
                retries=1,
            )
            return {
                "provider": self.provider_id,
                "status": "HEALTHY",
                "latency_ms": round((time.perf_counter() - t0) * 1000, 1),
            }
        except Exception as exc:
            return {
                "provider": self.provider_id,
                "status": "DEGRADED",
                "latency_ms": round((time.perf_counter() - t0) * 1000, 1),
                "error": str(exc)[:180],
            }

    async def fetch_live_matches(self) -> list[dict[str, Any]]:
        cached = cache_manager.get("sportmonks:livescores")
        if cached is not None:
            return cached
        raw = await _http_get_with_retry(
            f"{settings.sportmonks_base_url}/livescores",
            params={"api_token": settings.sportmonks_api_token, "include": "localteam,visitorteam,runs"},
        )
        normalized = [
            {
                "external_id": str(item.get("id")),
                "name": f"{item.get('localteam', {}).get('name', 'Home')} vs {item.get('visitorteam', {}).get('name', 'Away')}",
                "format": str(item.get("type", "T20")).upper(),
                "status": "LIVE",
                "status_text": item.get("note") or "Live match in progress",
                "venue": "International Stadium",
                "home_team_name": item.get("localteam", {}).get("name", "Home"),
                "away_team_name": item.get("visitorteam", {}).get("name", "Away"),
                "scores_raw": item.get("runs") or [],
                "is_demo": False,
                "provider_source": "sportmonks",
            }
            for item in (raw.get("data") or [])[:15]
        ]
        cache_manager.set("sportmonks:livescores", normalized, ttl_seconds=45)
        return normalized


class EntitySportProvider(CricketDataProvider):
    provider_id = "entitysport"
    display_name = "EntitySport Cricket REST v2"
    is_demo = False

    def is_configured(self) -> bool:
        return bool(settings.entitysport_token.strip())

    async def health_check(self) -> dict[str, Any]:
        if not self.is_configured():
            return {"provider": self.provider_id, "status": "UNCONFIGURED", "latency_ms": 0.0}
        t0 = time.perf_counter()
        try:
            await _http_get_with_retry(
                f"{settings.entitysport_base_url}/matches/",
                params={"token": settings.entitysport_token, "status": 3, "per_page": 5},
                timeout_sec=6.0,
                retries=1,
            )
            return {
                "provider": self.provider_id,
                "status": "HEALTHY",
                "latency_ms": round((time.perf_counter() - t0) * 1000, 1),
            }
        except Exception as exc:
            return {
                "provider": self.provider_id,
                "status": "DEGRADED",
                "latency_ms": round((time.perf_counter() - t0) * 1000, 1),
                "error": str(exc)[:180],
            }

    async def fetch_live_matches(self) -> list[dict[str, Any]]:
        cached = cache_manager.get("entitysport:live")
        if cached is not None:
            return cached
        raw = await _http_get_with_retry(
            f"{settings.entitysport_base_url}/matches/",
            params={"token": settings.entitysport_token, "status": 3, "per_page": 12},
        )
        items = raw.get("response", {}).get("items") or []
        normalized = [
            {
                "external_id": str(m.get("match_id")),
                "name": m.get("title", "Match"),
                "format": str(m.get("format_str", "T20")).upper(),
                "status": "LIVE",
                "status_text": m.get("status_note", ""),
                "venue": m.get("venue", {}).get("name", "Stadium"),
                "home_team_name": m.get("teama", {}).get("name", "Team A"),
                "away_team_name": m.get("teamb", {}).get("name", "Team B"),
                "scores_raw": [m.get("teama", {}), m.get("teamb", {})],
                "is_demo": False,
                "provider_source": "entitysport",
            }
            for m in items
        ]
        cache_manager.set("entitysport:live", normalized, ttl_seconds=45)
        return normalized


class DemoCricketProvider(CricketDataProvider):
    """
    Deterministic, clearly labelled DEMO MODE provider active whenever external
    commercial API keys are not configured. Never fakes real-time ticks as real broadcasts.
    """

    provider_id = "demo"
    display_name = "CricPulse Deterministic Demo Mode (Clearly Tagged DEMO)"
    is_demo = True

    def is_configured(self) -> bool:
        return True

    async def health_check(self) -> dict[str, Any]:
        return {
            "provider": self.provider_id,
            "status": "ACTIVE_DEMO_MODE",
            "latency_ms": 0.4,
            "note": "Serving deterministic sample fixtures clearly marked DEMO MATCH.",
        }

    async def fetch_live_matches(self) -> list[dict[str, Any]]:
        return []


class CentralCricketDataService:
    def __init__(self) -> None:
        self.providers: dict[str, CricketDataProvider] = {
            "cricapi": CricApiProvider(),
            "sportmonks": SportmonksProvider(),
            "entitysport": EntitySportProvider(),
            "demo": DemoCricketProvider(),
        }

    def active_provider(self) -> CricketDataProvider:
        pref = settings.cricket_provider.lower().strip()
        if pref in self.providers and self.providers[pref].is_configured():
            return self.providers[pref]
        if pref == "auto":
            for key in ("cricapi", "sportmonks", "entitysport"):
                if self.providers[key].is_configured():
                    return self.providers[key]
        return self.providers["demo"]

    async def all_provider_statuses(self) -> list[dict[str, Any]]:
        results = []
        active = self.active_provider().provider_id
        for key, prov in self.providers.items():
            hc = await prov.health_check()
            hc["display_name"] = prov.display_name
            hc["is_configured"] = prov.is_configured()
            hc["is_active"] = key == active
            hc["is_demo"] = prov.is_demo
            results.append(hc)
        return results


cricket_data_service = CentralCricketDataService()
