"""
Patient data backup/restore feature.

INTENTIONAL VULN (Insecure Deserialization - OWASP A08:2021 / CWE-502):
The restore endpoint deserializes a client-supplied blob with pickle.loads()
with no integrity check, no signature, and no restriction on what classes
can be reconstructed. Python's pickle format can execute arbitrary code
during deserialization via a crafted __reduce__ method - an attacker who
can get a victim or the server to deserialize their payload achieves
remote code execution, not just data corruption.
"""
import pickle
import base64
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from .. import models
from ..database import get_db
from ..auth import get_current_user

router = APIRouter(prefix="/api/v2/records", tags=["backup"])


class BackupIn(BaseModel):
    backup_data: str  # base64-encoded pickle blob


@router.post("/export-backup")
def export_backup(db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    """Exports the user's own records as a portable backup blob."""
    recs = db.query(models.HealthRecord).filter(models.HealthRecord.owner_id == user.id).all()
    payload = [
        {"title": r.title, "record_type": r.record_type, "content_text": r.content_text}
        for r in recs
    ]
    # VULN: pickle is used for a feature that should just use JSON. There's
    # no technical reason this needs pickle - using it here is exactly how
    # this vuln class shows up in real codebases: a "just works" shortcut.
    blob = pickle.dumps(payload)
    return {"backup_data": base64.b64encode(blob).decode()}


@router.post("/import-backup")
def import_backup(payload: BackupIn, db: Session = Depends(get_db),
                   user: models.User = Depends(get_current_user)):
    """Restores records from a previously exported backup blob."""
    try:
        raw = base64.b64decode(payload.backup_data)
        # VULN: pickle.loads on fully untrusted, client-supplied bytes.
        # No allowlist, no HMAC/signature check, no restricted unpickler.
        # A crafted blob with a __reduce__ method executes arbitrary code
        # the instant this line runs - before any of the restored data
        # is even inspected.
        restored = pickle.loads(raw)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Could not restore backup: {e}")

    created = []
    if isinstance(restored, list):
        for item in restored:
            if isinstance(item, dict) and "title" in item:
                rec = models.HealthRecord(
                    owner_id=user.id, uploaded_by_id=user.id,
                    title=item.get("title", "Restored record"),
                    record_type=item.get("record_type", "note"),
                    content_text=item.get("content_text", ""),
                )
                db.add(rec)
                created.append(rec.title)
    db.commit()
    return {"status": "restored", "records_created": created}
