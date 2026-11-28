import secrets
import time
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from .. import schemas, models
from ..database import get_db
from ..auth import (
    hash_password, verify_password, create_access_token, create_token,
    create_refresh_token, decode_token, get_current_user,
    create_mobile_token,
)

router = APIRouter(prefix="/api/v2/auth", tags=["auth"])


@router.post("/register", response_model=schemas.UserOut)
def register(payload: schemas.RegisterIn, db: Session = Depends(get_db)):
    if db.query(models.User).filter(models.User.email == payload.email).first():
        raise HTTPException(status_code=400, detail="Email already registered")
    # VULN API3: role taken directly from client input, no server-side
    # allowlist - a registration request can self-assign role="admin".
    user = models.User(
        email=payload.email,
        hashed_password=hash_password(payload.password),
        full_name=payload.full_name,
        role=payload.role or "patient",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    db.add(models.AuditLog(actor_id=user.id, action="register", detail=f"role={user.role}"))
    db.commit()
    return user


@router.post("/login", response_model=schemas.TokenOut)
def login(payload: schemas.LoginIn, db: Session = Depends(get_db)):
    # VULN-02: no rate limiting / lockout here - brute forceable.
    user = db.query(models.User).filter(models.User.email == payload.email).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    return schemas.TokenOut(
        access_token=create_access_token(user),
        refresh_token=create_refresh_token(user),
    )


@router.post("/refresh", response_model=schemas.TokenOut)
def refresh(refresh_token: str, db: Session = Depends(get_db)):
    payload = decode_token(refresh_token)
    if payload.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Wrong token type")
    user = db.query(models.User).filter(models.User.id == int(payload["sub"])).first()
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    # VULN: refresh tokens are never rotated or revoked - old ones stay valid
    # for their full 14-day lifetime even after use.
    return schemas.TokenOut(
        access_token=create_access_token(user),
        refresh_token=create_refresh_token(user),
    )


@router.get("/me", response_model=schemas.UserOut)
def me(user: models.User = Depends(get_current_user)):
    return user


@router.post("/mobile-login", response_model=schemas.TokenOut)
def mobile_login(payload: schemas.MobileLoginIn, db: Session = Depends(get_db)):
    """Separate login path for the mobile app client, using kid-based
    key lookup instead of the fixed web SECRET_KEY. See auth.py KID-01."""
    user = db.query(models.User).filter(models.User.email == payload.email).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    return schemas.TokenOut(
        access_token=create_mobile_token(user),
        refresh_token=create_refresh_token(user),
    )


# ── HOST-01: Host Header Injection -> Password Reset Link Poisoning ─────
# VULN (CWE-640 / Host Header Injection): the reset link is built from
# the Host header taken directly off the incoming request, with no
# allowlist against the application's real domain. An attacker who can
# get a victim to trigger a password reset with a spoofed Host (e.g. via
# an open proxy, a shared cache, or simply controlling a request that
# reaches this app through a misconfigured load balancer) can have the
# reset link point to a domain they control, capturing the token when
# the victim clicks it.
#
# This lab returns the generated link directly in the response - in a
# real deployment it would be emailed, never returned in the API
# response - so the vulnerability is directly observable without
# standing up a real mail server, the same simplification already used
# for the wearable webhook and backup features elsewhere in this app.
@router.post("/forgot-password")
def forgot_password(payload: schemas.ForgotPasswordIn, request: Request,
                     db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.email == payload.email).first()
    if not user:
        # Deliberately vague response either way - this part is NOT the bug.
        return {"status": "if that email exists, a reset link was generated"}

    expires_at = datetime.utcnow() + timedelta(minutes=15)
    token_id = secrets.token_urlsafe(24)
    reset_token = create_token(
        {"sub": str(user.id), "type": "password_reset", "jti": token_id},
        timedelta(minutes=15),
    )
    db.add(models.PasswordResetToken(
        jti=token_id,
        user_id=user.id,
        expires_at=expires_at,
    ))
    db.commit()

    # VULN: trusts X-Forwarded-Host / Host directly from the request,
    # with no comparison against a configured, trusted application domain.
    host = request.headers.get("x-forwarded-host") or request.headers.get("host", "medivulnx.com")
    reset_link = f"http://{host}/api/v2/auth/reset-password-page?token={reset_token}"

    return {"status": "reset link generated", "reset_link": reset_link}


@router.post("/reset-password")
def reset_password(payload: schemas.ResetPasswordIn, db: Session = Depends(get_db)):
    token_payload = decode_token(payload.token)
    if token_payload.get("type") != "password_reset":
        raise HTTPException(status_code=401, detail="Not a password reset token")

    token_id = token_payload.get("jti")
    user_id = token_payload.get("sub")
    if not isinstance(token_id, str) or not isinstance(user_id, str) or not user_id.isdigit():
        raise HTTPException(status_code=401, detail="Invalid password reset token")

    reset_record = db.query(models.PasswordResetToken).filter(
        models.PasswordResetToken.jti == token_id,
        models.PasswordResetToken.user_id == int(user_id),
        models.PasswordResetToken.used.is_(False),
    ).first()
    if not reset_record or reset_record.expires_at <= datetime.utcnow():
        raise HTTPException(status_code=400, detail="Invalid or expired password reset token")

    user = db.query(models.User).filter(models.User.id == int(user_id)).first()
    if not user:
        raise HTTPException(status_code=400, detail="Invalid password reset token")

    user.hashed_password = hash_password(payload.new_password)
    reset_record.used = True
    db.commit()
    return {"status": "password reset"}


@router.get("/reset-password-page", response_class=HTMLResponse)
def reset_password_page():
    return """<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><title>Reset password - MEDIVULN-X</title></head>
<body>
  <h1>Reset password</h1>
  <form id="reset-form">
    <label>New password <input id="new-password" type="password" required></label>
    <button type="submit">Reset password</button>
  </form>
  <p id="result" role="status"></p>
  <script>
    const token = new URLSearchParams(window.location.search).get("token") || "";
    document.getElementById("reset-form").addEventListener("submit", async event => {
      event.preventDefault();
      const response = await fetch("/api/v2/auth/reset-password", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          token,
          new_password: document.getElementById("new-password").value
        })
      });
      const result = await response.json();
      document.getElementById("result").textContent =
        response.ok ? "Password reset complete." : (result.detail || "Reset failed.");
    });
  </script>
</body>
</html>"""
