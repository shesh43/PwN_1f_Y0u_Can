"""
Real-time patient notifications over WebSocket.

INTENTIONAL VULNS:
1. Cross-Site WebSocket Hijacking (CSWSH) - CWE-346: the WebSocket handshake
   performs NO Origin header check. WebSocket connections are not subject
   to the browser's same-origin policy or CORS the way fetch()/XHR are -
   only the server can enforce it, by checking the Origin header during
   the handshake. This server never does, so any third-party page can
   open a socket to this endpoint from a victim's browser.
2. BOLA over WebSocket - CWE-639: after the handshake, the client sends a
   JSON message naming which patient_id to subscribe to. The server trusts
   that value directly instead of deriving it from the authenticated
   token's own subject claim - the exact same missing-ownership-check
   pattern as the REST BOLA findings, just over a persistent connection
   instead of a one-shot request.
"""
import asyncio
import json
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session

from ..database import SessionLocal
from ..auth import decode_token
from .. import models

router = APIRouter(tags=["notifications"])


@router.websocket("/api/v2/ws/notifications")
async def notifications_socket(websocket: WebSocket):
    # VULN (CSWSH): no check of websocket.headers.get("origin") here at all.
    # A compliant implementation would reject the handshake unless Origin
    # matches an allowlist, before calling accept().
    await websocket.accept()

    db: Session = SessionLocal()
    try:
        # First message establishes "identity" for this session.
        raw = await websocket.receive_text()
        try:
            init = json.loads(raw)
        except Exception:
            await websocket.send_json({"error": "expected JSON with token and patient_id"})
            await websocket.close()
            return

        token = init.get("token", "")
        # VULN (BOLA over WebSocket): patient_id is taken directly from the
        # client's message and used to decide whose data to stream, instead
        # of being derived from the token's own "sub" claim. The token only
        # proves *a* valid session exists - it is never checked against the
        # patient_id actually being subscribed to.
        subscribed_patient_id = init.get("patient_id")

        try:
            decode_token(token)  # only checks the token is validly signed
        except Exception:
            await websocket.send_json({"error": "invalid token"})
            await websocket.close()
            return

        await websocket.send_json({
            "status": "subscribed",
            "patient_id": subscribed_patient_id,
            "note": "You will now receive this patient's record notifications.",
        })

        # Stream "live" notifications - in this simulation, just the
        # patient's existing records, framed as notification events. A
        # real deployment would push genuinely new events; the BOLA is
        # identical either way; it depends on who the data is scoped to.
        while True:
            recs = db.query(models.HealthRecord).filter(
                models.HealthRecord.owner_id == subscribed_patient_id
            ).all()
            await websocket.send_json({
                "event": "records_snapshot",
                "patient_id": subscribed_patient_id,
                "records": [{"id": r.id, "title": r.title, "record_type": r.record_type} for r in recs],
            })
            await asyncio.sleep(5)

    except WebSocketDisconnect:
        pass
    finally:
        db.close()
