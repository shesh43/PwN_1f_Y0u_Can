"""
SMART-on-FHIR style OAuth2 authorization + consent flow.

This simulates the real-world pattern used by third-party healthcare
apps to request access to a patient's FHIR data (the "SMART App Launch"
framework used across Epic, Cerner, and most EHR vendors): a client app
redirects the patient to an authorize/consent step, the patient approves
a specific scope of access, an authorization code is issued, and the
client exchanges that code for a scoped access token.

Three intentional vulnerabilities live in this flow - see VULNS.md for
full writeups (OAUTH-REDIRECT-01, CONSENT-01, FHIR-SCOPE-01).
"""
import secrets
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from jose import jwt

from .. import models
from ..database import get_db
from ..auth import get_current_user, SECRET_KEY, ALGORITHM

router = APIRouter(prefix="/oauth", tags=["smart-on-fhir-oauth"])


class ConsentApproveIn(BaseModel):
    client_id: str
    redirect_uri: str
    scope: str
    state: str = ""
    patient_id: int  # see CONSENT-01 below


class TokenExchangeIn(BaseModel):
    grant_type: str
    code: str
    client_id: str


@router.get("/authorize")
def view_authorize_request(client_id: str, redirect_uri: str, scope: str,
                            state: str = "", db: Session = Depends(get_db),
                            user: models.User = Depends(get_current_user)):
    """Shows what a third-party app is requesting, before the patient
    approves via POST /oauth/consent. Read-only, informational."""
    client = db.query(models.OAuthClient).filter(models.OAuthClient.client_id == client_id).first()
    if not client:
        raise HTTPException(status_code=400, detail="Unknown client_id")
    return {
        "client_name": client.client_name,
        "requested_scope": scope,
        "redirect_uri": redirect_uri,
        "state": state,
        "message": f"'{client.client_name}' is requesting access: {scope}. "
                   f"POST to /oauth/consent to approve.",
    }


# ── CONSENT-01: Broken Consent Model ─────────────────────────────────────
# VULN (CWE-284 / Improper Access Control - broken consent enforcement):
# This endpoint grants access to whichever patient_id is named in the
# REQUEST BODY, rather than deriving the patient from the authenticated
# user's own identity. The authenticated user only proves "I am a
# logged-in patient", never "I am THIS patient, approving access to MY
# OWN data" - so any authenticated patient can mint a valid consent
# grant for ANY other patient's records, and that other patient is
# never involved or notified at all.
#
# ── OAUTH-REDIRECT-01: Unvalidated redirect_uri ─────────────────────────
# VULN (CWE-601 / Open Redirect, in an OAuth authorization code context):
# redirect_uri is taken directly from the request and stored/used
# as-is - it is NEVER compared against client.redirect_uri, the one
# actually registered for this client_id. An attacker who knows a valid
# client_id (these are not secret - they appear in every request made
# by the legitimate app) can substitute their own redirect_uri at this
# step, and the resulting authorization code gets delivered to a
# server they control instead of the legitimate app.
@router.post("/consent")
def approve_consent(payload: ConsentApproveIn, db: Session = Depends(get_db),
                     user: models.User = Depends(get_current_user)):
    client = db.query(models.OAuthClient).filter(models.OAuthClient.client_id == payload.client_id).first()
    if not client:
        raise HTTPException(status_code=400, detail="Unknown client_id")

    code = secrets.token_hex(16)
    auth_code = models.OAuthAuthCode(
        code=code,
        client_id=payload.client_id,
        patient_id=payload.patient_id,  # VULN: trusts client-supplied patient_id
        scope=payload.scope,
        redirect_uri_used=payload.redirect_uri,  # VULN: never checked against client.redirect_uri
    )
    db.add(auth_code)
    db.commit()

    return {
        "status": "consent approved",
        "redirect_to": f"{payload.redirect_uri}?code={code}&state={payload.state}",
    }


@router.post("/token")
def exchange_token(payload: TokenExchangeIn, db: Session = Depends(get_db)):
    auth_code = db.query(models.OAuthAuthCode).filter(
        models.OAuthAuthCode.code == payload.code,
        models.OAuthAuthCode.client_id == payload.client_id,
    ).first()
    if not auth_code or auth_code.used:
        raise HTTPException(status_code=400, detail="Invalid or already-used authorization code")

    auth_code.used = True
    db.commit()

    to_encode = {
        "sub": str(auth_code.patient_id),
        "scope": auth_code.scope,
        "client_id": auth_code.client_id,
        "type": "fhir_access",
        "exp": datetime.utcnow() + timedelta(minutes=60),
    }
    access_token = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return {
        "access_token": access_token,
        "token_type": "Bearer",
        "scope": auth_code.scope,
        "patient": str(auth_code.patient_id),
    }
