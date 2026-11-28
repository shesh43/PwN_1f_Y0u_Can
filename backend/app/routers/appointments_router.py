"""
Appointments - read access.

Follows the exact same pattern as the existing BOLA findings (API-02):
no ownership check on the patient_id lookup. This is not a new, separate
vulnerability - it's the same root cause (API-02) extended to one more
object type, which is why it isn't given its own finding ID in VULNS.md.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import models
from ..database import get_db
from ..auth import get_current_user

router = APIRouter(prefix="/api/v2/appointments", tags=["appointments"])


def _serialize(a: models.Appointment, db: Session):
    doctor = db.query(models.User).filter(models.User.id == a.doctor_id).first()
    return {
        "id": a.id,
        "patient_id": a.patient_id,
        "doctor_id": a.doctor_id,
        "doctor_name": doctor.full_name if doctor else None,
        "scheduled_at": a.scheduled_at.isoformat() if a.scheduled_at else None,
        "reason": a.reason,
        "status": a.status,
        "notes": a.notes,
    }


@router.get("")
def my_appointments(db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    appts = db.query(models.Appointment).filter(models.Appointment.patient_id == user.id).all()
    return [_serialize(a, db) for a in appts]


@router.get("/{patient_id}")
def appointments_for_patient(patient_id: int, db: Session = Depends(get_db),
                              user: models.User = Depends(get_current_user)):
    # Same missing ownership check as API-02 elsewhere in this app.
    appts = db.query(models.Appointment).filter(models.Appointment.patient_id == patient_id).all()
    return [_serialize(a, db) for a in appts]
