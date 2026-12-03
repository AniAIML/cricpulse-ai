from __future__ import annotations

import json
from fastapi import WebSocket


class MatchWebSocketHub:
    def __init__(self) -> None:
        self._rooms: dict[str, set[WebSocket]] = {}

    async def connect(self, match_id: str, ws: WebSocket) -> None:
        await ws.accept()
        self._rooms.setdefault(match_id, set()).add(ws)

    def disconnect(self, match_id: str, ws: WebSocket) -> None:
        if match_id in self._rooms:
            self._rooms[match_id].discard(ws)
            if not self._rooms[match_id]:
                self._rooms.pop(match_id, None)

    async def broadcast(self, match_id: str, payload: dict) -> None:
        dead: list[WebSocket] = []
        message = json.dumps(payload)
        for ws in self._rooms.get(match_id, set()):
            try:
                await ws.send_text(message)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(match_id, ws)

    @property
    def active_connections(self) -> int:
        return sum(len(v) for v in self._rooms.values())


ws_hub = MatchWebSocketHub()
