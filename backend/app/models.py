"""
MEDIVULN-X - Database models
INTENTIONALLY VULNERABLE APPLICATION - see VULNS.md in project root.
Do not deploy this anywhere public.
"""
from sqlalchemy import (
    Column, Integer, String, Boolean, DateTime, ForeignKey, Text, Float
)
from sqlalchemy.orm import declarative_base, relationship
from datetime import datetime

Base = declarative_base()


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    # VULN A02 (Cryptographic Failures): password stored with weak/fast hash
    # scheme deliberately configurable to a weak one - see auth.py
    hashed_password = Column(String, nullable=False)
    role = Column(String, default="patient")  # patient | doctor | pharmacist | admin
    full_name = Column(String)
    is_active = Column(Boolean, default=True)
    mfa_enabled = Column(Boolean, default=False)
    # VULN A07: MFA secret stored in plaintext instead of encrypted
    mfa_secret = Column(String, nullable=True)
    # VULN RACE-01: patient loyalty points balance, used by the reward
    # redemption endpoint which has a non-atomic check-then-act flaw.
    loyalty_points = Column(Integer, default=100)
    created_at = Column(DateTime, default=datetime.utcnow)

    records = relationship("HealthRecord", back_populates="owner", foreign_keys="HealthRecord.owner_id")


class HealthRecord(Base):
    __tablename__ = "health_records"
    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, ForeignKey("users.id"))
    uploaded_by_id = Column(Integer, ForeignKey("users.id"))
    title = Column(String)
    record_type = Column(String)  # lab_report | imaging | prescription | note
    file_path = Column(String)
    content_text = Column(Text)  # extracted/plain content, used by chatbot RAG
    is_shared_with_doctor = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    owner = relationship("User", back_populates="records", foreign_keys=[owner_id])


class Prescription(Base):
    __tablename__ = "prescriptions"
    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("users.id"))
    doctor_id = Column(Integer, ForeignKey("users.id"))
    medication = Column(String)
    quantity = Column(Integer)
    unit_price = Column(Float)
    refills_allowed = Column(Integer, default=0)
    refills_used = Column(Integer, default=0)
    status = Column(String, default="active")
    created_at = Column(DateTime, default=datetime.utcnow)


class Appointment(Base):
    __tablename__ = "appointments"
    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("users.id"))
    doctor_id = Column(Integer, ForeignKey("users.id"))
    scheduled_at = Column(DateTime)
    reason = Column(String)
    status = Column(String, default="scheduled")  # scheduled | completed | cancelled
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class RefillOrder(Base):
    __tablename__ = "refill_orders"
    id = Column(Integer, primary_key=True, index=True)
    prescription_id = Column(Integer, ForeignKey("prescriptions.id"))
    patient_id = Column(Integer, ForeignKey("users.id"))
    quantity = Column(Integer)
    total_price = Column(Float)
    status = Column(String, default="pending")
    created_at = Column(DateTime, default=datetime.utcnow)


class Message(Base):
    __tablename__ = "messages"
    id = Column(Integer, primary_key=True, index=True)
    sender_id = Column(Integer, ForeignKey("users.id"))
    recipient_id = Column(Integer, ForeignKey("users.id"))
    body = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)


class WearableReading(Base):
    __tablename__ = "wearable_readings"
    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("users.id"))
    device_id = Column(String)
    metric = Column(String)
    value = Column(Float)
    source_ip = Column(String, nullable=True)
    raw_payload = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id = Column(Integer, primary_key=True, index=True)
    actor_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    action = Column(String)
    detail = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)


class ChatSession(Base):
    __tablename__ = "chat_sessions"
    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime, default=datetime.utcnow)


class ChatMessage(Base):
    __tablename__ = "chat_messages"
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("chat_sessions.id"))
    role = Column(String)  # user | assistant | system
    content = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)


# ── SMART on FHIR - OAuth2 authorization + consent models ───────────────
class OAuthClient(Base):
    """A registered third-party app (e.g. a wellness app) allowed to
    request access to patient FHIR data via the SMART-on-FHIR-style
    OAuth2 flow below."""
    __tablename__ = "oauth_clients"
    id = Column(Integer, primary_key=True, index=True)
    client_id = Column(String, unique=True, index=True)
    client_name = Column(String)
    # The ONE trusted callback URL this client is allowed to receive
    # authorization codes at. See OAUTH-REDIRECT-01 in smart_oauth_router.py
    # for why this field being registered doesn't actually help here.
    redirect_uri = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)


class OAuthAuthCode(Base):
    """A short-lived authorization code issued after a patient approves
    a third-party app's consent request."""
    __tablename__ = "oauth_auth_codes"
    id = Column(Integer, primary_key=True, index=True)
    code = Column(String, unique=True, index=True)
    client_id = Column(String)
    patient_id = Column(Integer, ForeignKey("users.id"))
    scope = Column(String)
    redirect_uri_used = Column(String)
    used = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"
    id = Column(Integer, primary_key=True, index=True)
    jti = Column(String, unique=True, index=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    expires_at = Column(DateTime, nullable=False)
    used = Column(Boolean, default=False, nullable=False)
