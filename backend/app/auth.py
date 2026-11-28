"""
Auth utilities.
INTENTIONAL VULNS (see VULNS.md):
  - VULN-01: JWT signed with a weak, hardcoded secret (A02 / API8 Security Misconfig)
  - VULN-02: No rate limiting / lockout on login (API4 Unrestricted Resource Consumption)
  - VULN-03: JWT accepts alg "HS256" only at issue time, but the verification
             path trusts the header-declared alg without pinning it -> algorithm
             confusion is exploitable if an RS256 public key is ever exposed
             (kept as a design note; see VULNS.md for the exact repro).
"""
import os
from datetime import datetime, timedelta
from typing import Optional
from jose import jwt, JWTError
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from .database import get_db
from .models import User

# ── KID-01: path used for the mobile-token "kid" key lookup ─────────────
# VULN (CWE-22 / Path Traversal in JWT "kid" header handling): the mobile
# login flow below issues tokens signed with a key selected by the
# "kid" header, which is supposed to be a key filename inside KEYS_DIR.
# The lookup never sanitizes kid against path traversal, so an attacker
# can point it at ANY file on disk whose exact byte content they can
# predict (e.g. a file shipped with this open-source project itself),
# then sign their own forged token using that same file's bytes as the
# HMAC secret - the server will traverse to the identical file and
# "verify" successfully, because attacker and server end up using the
# exact same key.
KEYS_DIR = os.path.join(os.path.dirname(__file__), "keys")
os.makedirs(KEYS_DIR, exist_ok=True)

# VULN-01: weak, hardcoded, short JWT secret - a real target would leak this
# via source, .env in a repo, or brute force.
SECRET_KEY = "medivulnx2035"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30
REFRESH_TOKEN_EXPIRE_DAYS = 14

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
# HTTPBearer gives Swagger a simple "paste your token" Authorize box instead
# of a username/password/client_id form - matches our actual JSON login flow.
bearer_scheme = HTTPBearer()


def verify_password(plain, hashed):
    return pwd_context.verify(plain, hashed)


def hash_password(plain):
    return pwd_context.hash(plain)


def create_token(data: dict, expires_delta: timedelta):
    to_encode = data.copy()
    to_encode.update({"exp": datetime.utcnow() + expires_delta})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def create_access_token(user: User):
    return create_token(
        {"sub": str(user.id), "role": user.role, "type": "access"},
        timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
    )


def create_refresh_token(user: User):
    return create_token(
        {"sub": str(user.id), "type": "refresh"},
        timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS),
    )


def decode_token(token: str):
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    token = credentials.credentials
    # Mobile client tokens carry a "kid" header; route them through the
    # (vulnerable) kid-based verification path instead of the fixed secret.
    try:
        header = jwt.get_unverified_header(token)
        has_kid = "kid" in header
    except JWTError:
        has_kid = False

    payload = verify_mobile_token(token) if has_kid else decode_token(token)

    if payload.get("type") != "access":
        raise HTTPException(status_code=401, detail="Wrong token type")
    user_id = payload.get("sub")
    user = db.query(User).filter(User.id == int(user_id)).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User not found or inactive")
    return user


def require_role(*roles):
    def dep(user: User = Depends(get_current_user)):
        if user.role not in roles:
            raise HTTPException(status_code=403, detail="Insufficient role")
        return user
    return dep


# ── KID-01: mobile client token issuance + vulnerable verification ──────
_default_key_path = os.path.join(KEYS_DIR, "default.pem")
if not os.path.exists(_default_key_path):
    with open(_default_key_path, "w") as f:
        f.write("mobile-signing-key-2026-do-not-reuse")


def create_mobile_token(user: User) -> str:
    with open(_default_key_path) as f:
        key = f.read()
    to_encode = {
        "sub": str(user.id), "role": user.role, "type": "access",
        "exp": datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
    }
    # "kid" header names which file in KEYS_DIR holds the signing key.
    return jwt.encode(to_encode, key, algorithm=ALGORITHM, headers={"kid": "default"})


def verify_mobile_token(token: str) -> dict:
    try:
        header = jwt.get_unverified_header(token)
    except JWTError:
        raise HTTPException(status_code=401, detail="Malformed token")
    kid = header.get("kid", "default")
    key_name = "default.pem" if kid == "default" else kid

    # VULN: kid is used directly to build a filesystem path with NO
    # sanitization against "..", absolute paths, or null bytes. A
    # compliant implementation would map kid through a fixed allowlist
    # (e.g. {"default": default_key}) instead of touching the filesystem
    # with attacker-controlled input at all.
    key_path = os.path.join(KEYS_DIR, key_name)
    try:
        with open(key_path, "rb") as f:
            key = f.read()
    except OSError:
        raise HTTPException(status_code=401, detail="Unknown signing key")

    try:
        return jwt.decode(token, key, algorithms=[ALGORITHM])
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
