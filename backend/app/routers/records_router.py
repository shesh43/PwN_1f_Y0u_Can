import os
import uuid
import hashlib
import requests
from jinja2 import Template
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session


from .. import schemas, models
from ..database import get_db
from ..auth import get_current_user

router = APIRouter(prefix="/api/v2/records", tags=["records"])

UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

# VULN: no allowlist of extensions/content-types enforced (Unrestricted File Upload)
ALLOWED_EXT_DOCUMENTED_BUT_NOT_ENFORCED = {".pdf", ".jpg", ".png"}


@router.post("", response_model=schemas.RecordOut)
def create_record(payload: schemas.RecordCreateIn, db: Session = Depends(get_db),
                   user: models.User = Depends(get_current_user)):
    rec = models.HealthRecord(
        owner_id=user.id, uploaded_by_id=user.id, title=payload.title,
        record_type=payload.record_type, content_text=payload.content_text,
        is_shared_with_doctor=payload.is_shared_with_doctor,
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec


@router.post("/upload")
def upload_record(owner_id: int = Form(...), title: str = Form(...),
                   file: UploadFile = File(...), db: Session = Depends(get_db),
                   user: models.User = Depends(get_current_user)):
    # VULN A01/API1: owner_id taken from form data, not from the auth'd user
    # - lets a patient upload/attach a file to ANY patient's record set.
    # VULN A04/A05: no file type / size / content validation -> unrestricted
    # file upload (webshell-style .php/.py upload possible if server ever
    # serves the uploads dir with execution enabled).
    ext = os.path.splitext(file.filename)[1]
    fname = f"{uuid.uuid4().hex}{ext}"
    dest = os.path.join(UPLOAD_DIR, fname)
    with open(dest, "wb") as f:
        f.write(file.file.read())
    rec = models.HealthRecord(
        owner_id=owner_id, uploaded_by_id=user.id, title=title,
        record_type="upload", file_path=fname, content_text="",
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return {"id": rec.id, "stored_as": fname}


@router.post("/fetch-from-url", response_model=schemas.RecordOut)
def fetch_from_url(payload: schemas.FetchFromUrlIn, db: Session = Depends(get_db),
                    user: models.User = Depends(get_current_user)):
    """Lets a patient import a lab report their external provider hosted at a URL."""
    # VULN A10/API7 (SSRF): source_url is fetched server-side with no
    # scheme/host allowlist and no block on internal ranges
    # (127.0.0.1, 169.254.169.254, etc). Classic cloud-metadata SSRF target.
    try:
        resp = requests.get(payload.source_url, timeout=5)
        content = resp.text[:5000]
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Fetch failed: {e}")
    rec = models.HealthRecord(
        owner_id=user.id, uploaded_by_id=user.id, title=payload.title,
        record_type="imported", content_text=content,
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec


@router.get("/{record_id}", response_model=schemas.RecordOut)
def get_record(record_id: int, db: Session = Depends(get_db),
                user: models.User = Depends(get_current_user)):
    rec = db.query(models.HealthRecord).filter(models.HealthRecord.id == record_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Not found")
    # VULN A01/API1 (BOLA): no check that rec.owner_id == user.id or that a
    # requesting doctor is actually assigned to this patient. Any
    # authenticated user can read any record by incrementing the id.
    return rec


@router.get("", response_model=list[schemas.RecordOut])
def list_my_records(db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    return db.query(models.HealthRecord).filter(models.HealthRecord.owner_id == user.id).all()


# ── SSTI-01: Second-Order Server-Side Template Injection ────────────────
# VULN (CWE-1336 / SSTI, second-order): record.title and
# record.content_text were stored earlier via the completely ordinary
# POST /api/v2/records endpoint above - nothing about that endpoint is
# unsafe by itself, and a malicious payload planted there has NO effect
# at creation time. The vulnerability only fires later, when THIS
# different feature builds a Jinja2 TEMPLATE STRING by directly
# embedding that stored content, then parses it as a template rather
# than treating it as a plain value. Any Jinja2 syntax planted in an
# earlier, unrelated request gets evaluated here - including sandbox
# escapes capable of full code execution, not just expression evaluation.
@router.get("/{record_id}/summary")
def generate_visit_summary(record_id: int, db: Session = Depends(get_db),
                            user: models.User = Depends(get_current_user)):
    rec = db.query(models.HealthRecord).filter(models.HealthRecord.id == record_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Not found")

    # VULN: stored, attacker-reachable fields are concatenated directly
    # into the template SOURCE before Template() ever parses it - not
    # passed in safely as render() context variables.
    template_source = (
        f"Visit Summary for {user.full_name}\n"
        f"Record: {rec.title}\n"
        f"Details: {rec.content_text}\n"
    )
    try:
        rendered = Template(template_source).render()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Could not render summary: {e}")

    return {"record_id": record_id, "summary": rendered}


# ── IDOR-02: Predictable "Secure" Share Link (Indirect Reference) ───────
# VULN (CWE-330 / Insecure Direct Object Reference via predictable
# indirect reference): share tokens LOOK like opaque random identifiers
# (hex hashes), but are actually a simple, unsalted hash of the record's
# own sequential ID. An attacker who is ever given one legitimate share
# link (e.g. for their own record) can observe the pattern and compute
# every other record's token locally, without ever being granted access
# to it - a materially different root cause from the plain sequential-ID
# BOLA findings elsewhere in this app, because the reference APPEARS
# unguessable even though it fully is.
def _compute_share_token(record_id: int) -> str:
    # No per-record random salt, no server-side secret mixed in - purely
    # a function of the public, guessable record_id.
    return hashlib.md5(str(record_id).encode()).hexdigest()


@router.post("/{record_id}/share-link")
def create_share_link(record_id: int, db: Session = Depends(get_db),
                       user: models.User = Depends(get_current_user)):
    rec = db.query(models.HealthRecord).filter(models.HealthRecord.id == record_id).first()
    if not rec or rec.owner_id != user.id:
        raise HTTPException(status_code=403, detail="You can only share your own records")
    token = _compute_share_token(record_id)
    return {"share_token": token, "share_url": f"/api/v2/records/shared/{token}"}


@router.get("/shared/{token}")
def get_shared_record(token: str, db: Session = Depends(get_db)):
    # Intentionally unauthenticated - this is meant to be a "public link"
    # feature. The vulnerability is that the token is far more guessable
    # than it looks, not that public links exist at all.
    for rec in db.query(models.HealthRecord).all():
        if _compute_share_token(rec.id) == token:
            return {"id": rec.id, "title": rec.title, "content_text": rec.content_text,
                    "record_type": rec.record_type, "owner_id": rec.owner_id}
    raise HTTPException(status_code=404, detail="Invalid or expired share link")
