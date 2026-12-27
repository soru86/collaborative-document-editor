"""WebSocket room for one document.

The session cookie authenticates the caller. A stranger is closed with
the same not-found outcome as the HTTP routes: the socket does not stay
open, and the document's existence stays private.
"""

import uuid

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session

from app.access import load_for_read
from app.collab import get_hub
from app.constants import SESSION_COOKIE
from app.db import session_factory
from app.errors import AppError
from app.models import Session as SessionRow
from app.models import User, utcnow

router = APIRouter(tags=["collab"])


def _user_from_socket(db: Session, websocket: WebSocket) -> User | None:
    """Return the signed-in user, or None when the cookie is missing or stale."""

    session_id = websocket.cookies.get(SESSION_COOKIE)
    if not session_id:
        return None
    row = db.get(SessionRow, session_id)
    if row is None or row.expires_at <= utcnow():
        return None
    return row.user


@router.websocket("/documents/{document_id}/collab")
async def collaborate(websocket: WebSocket, document_id: uuid.UUID) -> None:
    """Sync the Yjs room for a document the caller can open."""

    db = session_factory()()
    try:
        user = _user_from_socket(db, websocket)
        if user is None:
            await websocket.close(code=4401)
            return
        try:
            load_for_read(db, document_id, user)
        except AppError:
            await websocket.close(code=4404)
            return
    finally:
        db.close()

    await websocket.accept()
    try:
        await get_hub().serve(websocket, document_id)
    except WebSocketDisconnect:
        return
