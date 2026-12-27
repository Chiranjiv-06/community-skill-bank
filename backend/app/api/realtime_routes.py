"""
app/api/realtime_routes.py

Module 17 — Real-Time WebSocket API Endpoints.
Provides authenticated full-duplex WebSocket communication for live notifications,
operational incident updates, assignment pipeline changes, and admin monitoring.

Supports:
1. Ephemeral single-use WebSocket tickets via POST /api/ws/ticket (avoids JWTs in WS URLs)
2. Sec-WebSocket-Protocol subprotocol auth (echoes selected subprotocol)
3. Legacy ?token=<jwt> fallback (deprecated)
"""

import json
import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect, status
from sqlalchemy.orm import Session

from app.database.dependencies import get_db
from app.models.user import User
from app.services.realtime_service import realtime_manager
from app.schemas.schemas import RealtimeStatusOut
from app.utils.security import (
    get_current_admin,
    get_current_user,
    get_user_from_jwt_token,
    ws_ticket_store,
    _load_active_user_by_id,
)

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/ws",
    tags=["Real-Time"],
)


@router.post(
    "/ticket",
    summary="Issue short-lived single-use WebSocket handshake ticket",
)
def issue_websocket_ticket(
    current_user: User = Depends(get_current_user),
):
    """Exchange a valid Bearer JWT for a 30-second single-use opaque WebSocket ticket."""
    ticket = ws_ticket_store.issue(current_user.id)
    return {"ticket": ticket, "expires_in_seconds": 30}


@router.websocket("")
@router.websocket("/")
async def websocket_endpoint(
    websocket: WebSocket,
    ticket: Optional[str] = Query(None, description="Short-lived single-use WebSocket ticket"),
    token: Optional[str] = Query(None, description="Legacy JWT Bearer access token"),
    db: Session = Depends(get_db),
):
    """
    Authenticated WebSocket endpoint for real-time notification and event streaming.
    """
    subprotocol_used: Optional[str] = None
    user: Optional[User] = None

    try:
        if ticket:
            user_id = ws_ticket_store.consume(ticket)
            if user_id is None:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid or expired WebSocket ticket",
                )
            user = _load_active_user_by_id(str(user_id), db)
        else:
            raw_token = token
            if not raw_token and "sec-websocket-protocol" in websocket.headers:
                raw_header = websocket.headers.get("sec-websocket-protocol", "")
                protocols = [p.strip() for p in raw_header.split(",") if p.strip()]
                if len(protocols) >= 2 and protocols[0].lower() in ("bearer", "jwt"):
                    raw_token = protocols[1]
                    subprotocol_used = protocols[0]
                elif protocols:
                    raw_token = protocols[0]
                    subprotocol_used = protocols[0]

            user = get_user_from_jwt_token(token=raw_token or "", db=db)
    except HTTPException as e:
        logger.warning(f"WebSocket authentication failed: {e.detail}")
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason=e.detail)
        return
    except Exception as e:
        logger.warning(f"Unexpected error during WebSocket authentication: {e}")
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Authentication failed")
        return

    # Connection accepted and registered
    await realtime_manager.connect(
        user_id=user.id,
        role=user.role,
        websocket=websocket,
        subprotocol=subprotocol_used,
    )

    # Send handshake confirmation
    try:
        await websocket.send_json({
            "event": "connection.established",
            "user_id": user.id,
            "role": user.role,
            "message": "Connected to Community Skill Bank real-time stream",
        })
    except Exception as e:
        logger.warning(f"Failed to send initial handshake to user {user.id}: {e}")
        realtime_manager.disconnect(user_id=user.id, websocket=websocket)
        return

    # Keep-alive & message processing loop
    try:
        while True:
            data_text = await websocket.receive_text()
            try:
                data = json.loads(data_text)
            except Exception:
                data = {"type": data_text}

            msg_type = data.get("type") if isinstance(data, dict) else data_text
            if msg_type in ("ping", "heartbeat"):
                await websocket.send_json({"type": "pong"})
            elif isinstance(data, dict) and data.get("action") == "ping":
                await websocket.send_json({"action": "pong"})
    except WebSocketDisconnect:
        realtime_manager.disconnect(user_id=user.id, websocket=websocket)
    except Exception as e:
        logger.info(f"WebSocket connection closed for user {user.id}: {e}")
        realtime_manager.disconnect(user_id=user.id, websocket=websocket)


@router.get(
    "/status",
    response_model=RealtimeStatusOut,
    summary="Get real-time connection status (Admin only)",
)
def get_realtime_status(
    _admin: User = Depends(get_current_admin),
):
    """
    Return active WebSocket connection counts and metrics for the real-time manager.
    """
    metrics = realtime_manager.get_status()
    return RealtimeStatusOut(
        connected_users_count=metrics["connected_users_count"],
        active_sockets_count=metrics["active_sockets_count"],
        connected_admins_count=metrics["connected_admins_count"],
    )
