import time
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session


from .. import schemas, models
from ..database import get_db
from ..auth import get_current_user

router = APIRouter(prefix="/api/v2/pharmacy", tags=["pharmacy"])


@router.get("/prescriptions/{patient_id}", response_model=list[schemas.PrescriptionOut])
def list_prescriptions(patient_id: int, db: Session = Depends(get_db),
                        user: models.User = Depends(get_current_user)):
    # VULN A01/API1: no ownership/role check - any user can view any
    # patient's prescriptions by id.
    return db.query(models.Prescription).filter(models.Prescription.patient_id == patient_id).all()


@router.post("/refill")
def request_refill(payload: schemas.RefillRequestIn, db: Session = Depends(get_db),
                    user: models.User = Depends(get_current_user)):
    presc = db.query(models.Prescription).filter(models.Prescription.id == payload.prescription_id).first()
    if not presc:
        raise HTTPException(status_code=404, detail="Prescription not found")

    # VULN A01: no check that presc.patient_id == user.id - any patient can
    # refill (and receive) another patient's prescription.
    # VULN A04/API6 (Broken business flow / Insecure Design): quantity is
    # taken directly from client input and never checked against
    # refills_allowed/refills_used, and unit_price is trusted from the DB
    # record but total is computed without any cap -> free-quantity abuse.
    total_price = presc.unit_price * payload.quantity

    order = models.RefillOrder(
        prescription_id=presc.id,
        patient_id=presc.patient_id,
        quantity=payload.quantity,
        total_price=total_price,
        status="approved",  # VULN: auto-approved, no pharmacist review step
    )
    db.add(order)
    db.commit()
    db.refresh(order)
    return {
        "order_id": order.id,
        "quantity": order.quantity,
        "total_price": order.total_price,
        "status": order.status,
    }


# ── RACE-01: Loyalty Points Redemption - TOCTOU Race Condition ──────────
# VULN (CWE-362 / Race Condition, Time-of-Check to Time-of-Use):
# This endpoint reads the user's loyalty_points balance, then - after a
# simulated processing delay representing a real downstream call (a
# pharmacy benefits API, an inventory check) - writes the deducted
# balance back. Nothing locks the row or wraps the read+write in an
# atomic transaction, so two requests arriving concurrently can both
# pass the balance check before either one commits its deduction,
# letting an attacker redeem a reward multiple times for the cost of one.
REWARD_CATALOG = {
    "free_consultation": 100,
    "premium_wellness_kit": 250,
}


@router.post("/redeem-reward")
def redeem_reward(payload: schemas.RedeemRewardIn, db: Session = Depends(get_db),
                   user: models.User = Depends(get_current_user)):
    cost = REWARD_CATALOG.get(payload.reward_id)
    if cost is None:
        raise HTTPException(status_code=400, detail="Unknown reward_id")

    # --- TIME OF CHECK ---
    current = db.query(models.User).filter(models.User.id == user.id).first()
    if current.loyalty_points < cost:
        raise HTTPException(status_code=400, detail="Insufficient loyalty points")

    # VULN: simulated processing delay (e.g. calling a benefits/inventory
    # API in a real system) sitting BETWEEN the check and the write below,
    # with no row lock and no atomic compare-and-set. This is exactly the
    # window a real race condition exploits - slow downstream calls are
    # what create this window in production systems, not artificial delay
    # for its own sake.
    time.sleep(0.15)

    # --- TIME OF USE ---
    current.loyalty_points = current.loyalty_points - cost
    db.commit()
    db.refresh(current)
    return {
        "reward_id": payload.reward_id,
        "cost": cost,
        "remaining_points": current.loyalty_points,
        "status": "redeemed",
    }


@router.get("/my-points")
def my_points(user: models.User = Depends(get_current_user)):
    return {"loyalty_points": user.loyalty_points}
