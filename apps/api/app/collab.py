"""In-process Yjs rooms for live document editing.

One API process owns the rooms. Each room loads `documents.ydoc_state`
on first connect and writes it back when the last editor leaves. Restore
clears that snapshot and drops the room so the next editor seeds from HTML.
"""

from __future__ import annotations

import asyncio
import uuid
from typing import Any

from anyio import Lock
from fastapi import WebSocket
from pycrdt import Doc
from pycrdt.websocket import WebsocketServer, YRoom
from sqlalchemy.orm import Session

from app.db import session_factory
from app.models import Document
from app.services.ydoc_seed import seed_ydoc_from_html

_hub: CollabHub | None = None


class FastAPIChannel:
    """Adapter so pycrdt can speak to a FastAPI WebSocket."""

    def __init__(self, websocket: WebSocket, path: str) -> None:
        self._websocket = websocket
        self._path = path
        self._send_lock = Lock()

    @property
    def path(self) -> str:
        return self._path

    def __aiter__(self) -> FastAPIChannel:
        return self

    async def __anext__(self) -> bytes:
        try:
            return await self.recv()
        except Exception as exc:
            raise StopAsyncIteration from exc

    async def recv(self) -> bytes:
        message = await self._websocket.receive_bytes()
        return bytes(message)

    async def send(self, message: bytes) -> None:
        async with self._send_lock:
            await self._websocket.send_bytes(message)


class CollabHub:
    """Owns the WebsocketServer and the sockets currently in each room."""

    def __init__(self) -> None:
        self.server = WebsocketServer(auto_clean_rooms=False, rooms_ready=True)
        self._sockets: dict[str, set[WebSocket]] = {}
        self._room_lock = Lock()
        self._runner: asyncio.Task[None] | None = None

    async def start(self) -> None:
        """Start the room server. Called from the FastAPI lifespan."""

        self._runner = asyncio.create_task(self.server.start())
        await self.server.started.wait()

    async def stop(self) -> None:
        """Stop every room and persist nothing further."""

        if self.server.running:
            await self.server.stop()
        if self._runner is not None:
            await self._runner
            self._runner = None

    async def serve(self, websocket: WebSocket, document_id: uuid.UUID) -> None:
        """Join `document_id`, then persist Yjs state when this socket leaves."""

        room_name = str(document_id)
        async with self._room_lock:
            await self._ensure_room(document_id)
            self._sockets.setdefault(room_name, set()).add(websocket)
            room = self.server.rooms[room_name]
            self._persist(document_id, room.ydoc.get_update())
        channel = FastAPIChannel(websocket, room_name)
        try:
            await self.server.serve(channel)
        finally:
            async with self._room_lock:
                sockets = self._sockets.get(room_name, set())
                sockets.discard(websocket)
                live_room = self.server.rooms.get(room_name)
                # A restore deletes the room first so this persist cannot
                # write the pre-restore Yjs state back over the snapshot.
                if live_room is not None:
                    self._persist(document_id, live_room.ydoc.get_update())
                if not sockets:
                    self._sockets.pop(room_name, None)
                    if room_name in self.server.rooms:
                        await self.server.delete_room(name=room_name)

    async def reset_document(self, document_id: uuid.UUID) -> None:
        """Drop live state after a version restore so editors reload HTML."""

        room_name = str(document_id)
        async with self._room_lock:
            sockets = list(self._sockets.pop(room_name, set()))
            if room_name in self.server.rooms:
                await self.server.delete_room(name=room_name)
        for socket in sockets:
            try:
                await socket.close(code=4400)
            except Exception:
                pass
        db = session_factory()()
        try:
            document = db.get(Document, document_id)
            if document is not None:
                document.ydoc_state = None
                db.commit()
        finally:
            db.close()

    async def _ensure_room(self, document_id: uuid.UUID) -> None:
        room_name = str(document_id)
        if room_name in self.server.rooms:
            return
        ydoc: Any = Doc()
        html = "<p></p>"
        db = session_factory()()
        try:
            document = db.get(Document, document_id)
            if document is not None:
                html = document.content_html
                if document.ydoc_state:
                    ydoc.apply_update(document.ydoc_state)
        finally:
            db.close()
        seed_ydoc_from_html(ydoc, html)

        def _on_update(_event: object) -> None:
            self._persist(document_id, ydoc.get_update())

        ydoc.observe(_on_update)
        self.server.rooms[room_name] = YRoom(ydoc=ydoc, ready=True)

    def _persist(self, document_id: uuid.UUID, state: bytes) -> None:
        db: Session = session_factory()()
        try:
            document = db.get(Document, document_id)
            if document is not None:
                document.ydoc_state = state
                db.commit()
        finally:
            db.close()


def get_hub() -> CollabHub:
    """Return the process hub, creating it if the lifespan has not yet."""

    global _hub
    if _hub is None:
        _hub = CollabHub()
    return _hub


def set_hub(hub: CollabHub | None) -> None:
    """Replace the process hub. Tests and lifespan use this."""

    global _hub
    _hub = hub


