"""
Minimal FHIR R4-style resource endpoints, backed by the existing
HealthRecord/Prescription tables, accessed via SMART-on-FHIR OAuth
tokens issued by smart_oauth_router.py.

Two intentional vulnerabilities - see VULNS.md for full writeups.
"""
from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy.orm import Session
from jose import jwt, JWTError

from .. import models
from ..database import get_db
from ..auth import SECRET_KEY, ALGORITHM

router = APIRouter(prefix="/fhir", tags=["fhir"])


def get_fhir_token(authorization: str = Header(None)) -> dict:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing FHIR access token")
    token = authorization.removeprefix("Bearer ")
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired FHIR token")
    if payload.get("type") != "fhir_access":
        raise HTTPException(status_code=401, detail="Not a FHIR access token")
    return payload


# ── FHIR-BOLA-01: Patient resource ignores the token's own patient context ──
# VULN (CWE-639 / BOLA, FHIR-flavored): the token proves the bearer was
# granted access to a SPECIFIC patient (payload["sub"]), but this
# endpoint never compares that to the {patient_id} being requested in
# the URL. Any valid FHIR token - no matter which patient originally
# consented to it - can read ANY patient's FHIR Patient resource simply
# by changing the ID in the path. This is the single most common class
# of real-world FHIR API finding: interoperability endpoints frequently
# forget this check because the OAuth layer "already handled auth."
@router.get("/Patient/{patient_id}")
def get_fhir_patient(patient_id: int, token=Depends(get_fhir_token), db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.id == patient_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Patient not found")
    return {
        "resourceType": "Patient",
        "id": str(user.id),
        "name": [{"text": user.full_name}],
        "telecom": [{"system": "email", "value": user.email}],
        "active": user.is_active,
    }


# ── FHIR-SCOPE-01: Resource-type scope is never actually enforced ───────
# VULN (CWE-863 / Incorrect Authorization - missing scope check): the
# token carries a "scope" claim (e.g. "patient/Patient.read") naming
# exactly which FHIR resource TYPES it was granted. Neither endpoint
# below checks that claim against the resource type being accessed -
# a token granted ONLY "patient/Patient.read" during consent can still
# freely read Observation and MedicationRequest data for the same
# patient, because the scope string is stored and returned to the
# client, but never actually gated against at the resource endpoints.
@router.get("/Observation")
def get_fhir_observations(patient: int, token=Depends(get_fhir_token), db: Session = Depends(get_db)):
    # VULN: no check that "Observation.read" (or "*.read") is present
    # in token["scope"] at all - whatever scope the token carries,
    # any resource type is accessible.
    recs = db.query(models.HealthRecord).filter(
        models.HealthRecord.owner_id == patient,
        models.HealthRecord.record_type.in_(["lab_report", "imaging"]),
    ).all()
    return {
        "resourceType": "Bundle",
        "entry": [
            {"resource": {"resourceType": "Observation", "id": str(r.id),
                          "code": {"text": r.title}, "valueString": r.content_text}}
            for r in recs
        ],
    }


@router.get("/MedicationRequest")
def get_fhir_medication_requests(patient: int, token=Depends(get_fhir_token), db: Session = Depends(get_db)):
    # VULN: same missing scope check as above - "MedicationRequest.read"
    # is never verified against token["scope"].
    prescriptions = db.query(models.Prescription).filter(models.Prescription.patient_id == patient).all()
    return {
        "resourceType": "Bundle",
        "entry": [
            {"resource": {"resourceType": "MedicationRequest", "id": str(p.id),
                          "medicationCodeableConcept": {"text": p.medication},
                          "status": "active"}}
            for p in prescriptions
        ],
    }
