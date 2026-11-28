"""
Seeds the database with a realistic, interconnected dataset across every
role - patients, doctors, pharmacists, admins, health records,
prescriptions, refill history, messages, wearable readings, appointments,
and OAuth-connected apps - so the platform feels like it has been running
for a while rather than starting empty. Run once after first starting the
server, or delete backend/medivulnx.db and rerun to reset.

No vulnerability is pre-exploited here - all seeded content is ordinary,
benign platform activity. Finding and exploiting the planted
vulnerabilities is left entirely to the person testing this app.
"""
import sys
import os
from datetime import datetime, timedelta
sys.path.insert(0, os.path.dirname(__file__))

from app.database import SessionLocal, init_db
from app.auth import hash_password
from app import models

init_db()
db = SessionLocal()

if db.query(models.User).count() > 0:
    print("DB already seeded. Delete backend/medivulnx.db to reset.")
    sys.exit(0)

now = datetime.utcnow()

# ── Users ─────────────────────────────────────────────────────────────
users = [
    # Patients
    models.User(email="alice.patient@medivulnx.com", hashed_password=hash_password("Patient123!"),
                full_name="Alice Patient", role="patient"),
    models.User(email="bob.patient@medivulnx.com", hashed_password=hash_password("Patient123!"),
                full_name="Bob Patient", role="patient"),
    models.User(email="carlos.mendez@medivulnx.com", hashed_password=hash_password("Patient123!"),
                full_name="Carlos Mendez", role="patient"),
    models.User(email="diana.okafor@medivulnx.com", hashed_password=hash_password("Patient123!"),
                full_name="Diana Okafor", role="patient"),
    models.User(email="emily.tran@medivulnx.com", hashed_password=hash_password("Patient123!"),
                full_name="Emily Tran", role="patient"),
    models.User(email="frank.russo@medivulnx.com", hashed_password=hash_password("Patient123!"),
                full_name="Frank Russo", role="patient"),
    models.User(email="grace.kim@medivulnx.com", hashed_password=hash_password("Patient123!"),
                full_name="Grace Kim", role="patient"),
    # Doctors
    models.User(email="dr.chen@medivulnx.com", hashed_password=hash_password("Doctor123!"),
                full_name="Dr. Sarah Chen", role="doctor"),
    models.User(email="dr.osei@medivulnx.com", hashed_password=hash_password("Doctor123!"),
                full_name="Dr. Michael Osei", role="doctor"),
    models.User(email="dr.nair@medivulnx.com", hashed_password=hash_password("Doctor123!"),
                full_name="Dr. Priya Nair", role="doctor"),
    # Pharmacists
    models.User(email="pharm.rao@medivulnx.com", hashed_password=hash_password("Pharm123!"),
                full_name="Raj Rao", role="pharmacist"),
    models.User(email="pharm.foster@medivulnx.com", hashed_password=hash_password("Pharm123!"),
                full_name="Linda Foster", role="pharmacist"),
    # Admins
    models.User(email="admin@medivulnx.com", hashed_password=hash_password("Admin123!"),
                full_name="System Admin", role="admin"),
    models.User(email="jordan.lee@medivulnx.com", hashed_password=hash_password("Admin123!"),
                full_name="Jordan Lee", role="admin"),
]
db.add_all(users)
db.commit()
for u in users:
    db.refresh(u)

(alice, bob, carlos, diana, emily, frank, grace,
 dr_chen, dr_osei, dr_nair,
 pharm_rao, pharm_foster,
 admin, jordan) = users

# ── Health Records ────────────────────────────────────────────────────
records = [
    # Alice - Dr. Chen (Internal Medicine)
    models.HealthRecord(owner_id=alice.id, uploaded_by_id=dr_chen.id, title="Annual Bloodwork",
                         record_type="lab_report",
                         content_text="CBC panel normal. Cholesterol slightly elevated at 210 mg/dL. Recommend dietary changes and recheck in 6 months."),
    models.HealthRecord(owner_id=alice.id, uploaded_by_id=alice.id, title="Chest X-Ray",
                         record_type="imaging", content_text="No abnormalities detected."),
    models.HealthRecord(owner_id=alice.id, uploaded_by_id=dr_chen.id, title="Annual Physical - Follow-up Note",
                         record_type="note",
                         content_text="Patient reports feeling well. BP 118/76, HR 72. Continue current statin therapy. Return in 12 months or sooner if symptoms arise."),

    # Bob - Dr. Chen (diabetes management)
    models.HealthRecord(owner_id=bob.id, uploaded_by_id=dr_chen.id, title="Diabetes Panel",
                         record_type="lab_report",
                         content_text="HbA1c 7.2%. Recommend dosage review with endocrinologist. Fasting glucose 142 mg/dL."),
    models.HealthRecord(owner_id=bob.id, uploaded_by_id=bob.id, title="Cardiology Follow-up",
                         record_type="note",
                         content_text="Blood pressure 130/85. Follow up in 3 months."),

    # Carlos - Dr. Osei (Cardiology / hypertension)
    models.HealthRecord(owner_id=carlos.id, uploaded_by_id=dr_osei.id, title="Blood Pressure Panel",
                         record_type="lab_report",
                         content_text="24-hour ambulatory BP monitoring: average 148/94 mmHg. Consistent with stage 2 hypertension. Adjusting medication."),
    models.HealthRecord(owner_id=carlos.id, uploaded_by_id=dr_osei.id, title="Echocardiogram Summary",
                         record_type="imaging",
                         content_text="Mild left ventricular hypertrophy. Ejection fraction 58%. No significant valvular disease."),
    models.HealthRecord(owner_id=carlos.id, uploaded_by_id=dr_osei.id, title="Cardiology Consultation Note",
                         record_type="note",
                         content_text="Patient started on Lisinopril 20mg daily. Discussed sodium restriction and home BP monitoring. Recheck in 4 weeks."),

    # Diana - Dr. Nair (OB/GYN, prenatal)
    models.HealthRecord(owner_id=diana.id, uploaded_by_id=dr_nair.id, title="Prenatal Ultrasound - 20 Week Anatomy Scan",
                         record_type="imaging",
                         content_text="Fetal growth appropriate for gestational age. All anatomical structures within normal limits. Placenta anterior, no previa."),
    models.HealthRecord(owner_id=diana.id, uploaded_by_id=dr_nair.id, title="Glucose Tolerance Test",
                         record_type="lab_report",
                         content_text="1-hour glucose challenge: 118 mg/dL. Within normal range, no further testing required at this time."),
    models.HealthRecord(owner_id=diana.id, uploaded_by_id=dr_nair.id, title="OB Follow-up Note",
                         record_type="note",
                         content_text="Fundal height consistent with dates. Fetal heart tones 145 bpm. Patient reports mild lower back pain, advised prenatal yoga."),

    # Emily - Dr. Chen (routine care)
    models.HealthRecord(owner_id=emily.id, uploaded_by_id=dr_chen.id, title="Annual Physical - Bloodwork",
                         record_type="lab_report",
                         content_text="All values within normal range. Vitamin D slightly low at 28 ng/mL, recommend supplementation."),
    models.HealthRecord(owner_id=emily.id, uploaded_by_id=dr_chen.id, title="Flu Vaccination Record",
                         record_type="note",
                         content_text="Administered seasonal influenza vaccine, quadrivalent. No adverse reaction observed in clinic."),

    # Frank - Dr. Chen (post-surgical)
    models.HealthRecord(owner_id=frank.id, uploaded_by_id=dr_chen.id, title="Post-Op Note - Knee Arthroscopy",
                         record_type="note",
                         content_text="Post-operative day 5. Incision sites clean, dry, intact. Range of motion improving. Continue PT as scheduled."),
    models.HealthRecord(owner_id=frank.id, uploaded_by_id=frank.id, title="Physical Therapy Progress Note",
                         record_type="note",
                         content_text="Week 3 of PT. Range of motion now 0-110 degrees flexion. Strength improving. Patient tolerating exercises well."),

    # Grace - Dr. Chen (young adult wellness)
    models.HealthRecord(owner_id=grace.id, uploaded_by_id=dr_chen.id, title="Annual Wellness Exam",
                         record_type="note",
                         content_text="Healthy young adult, no acute concerns. BMI 22.1. Discussed preventive care and vaccination schedule."),
    models.HealthRecord(owner_id=grace.id, uploaded_by_id=dr_chen.id, title="Allergy Panel Results",
                         record_type="lab_report",
                         content_text="Mild sensitivity to tree pollen and dust mites. No food allergies detected. Recommend seasonal antihistamine as needed."),
]
db.add_all(records)
db.commit()

# ── Prescriptions ─────────────────────────────────────────────────────
prescriptions = [
    models.Prescription(patient_id=alice.id, doctor_id=dr_chen.id, medication="Atorvastatin 10mg",
                         quantity=30, unit_price=0.85, refills_allowed=3, refills_used=0),
    models.Prescription(patient_id=bob.id, doctor_id=dr_chen.id, medication="Metformin 500mg",
                         quantity=60, unit_price=0.40, refills_allowed=5, refills_used=1),
    models.Prescription(patient_id=carlos.id, doctor_id=dr_osei.id, medication="Lisinopril 20mg",
                         quantity=30, unit_price=0.55, refills_allowed=3, refills_used=2),
    models.Prescription(patient_id=carlos.id, doctor_id=dr_osei.id, medication="Amlodipine 5mg",
                         quantity=30, unit_price=0.60, refills_allowed=2, refills_used=0),
    models.Prescription(patient_id=diana.id, doctor_id=dr_nair.id, medication="Prenatal Vitamins",
                         quantity=90, unit_price=0.25, refills_allowed=6, refills_used=5),
    models.Prescription(patient_id=emily.id, doctor_id=dr_chen.id, medication="Loratadine 10mg",
                         quantity=30, unit_price=0.30, refills_allowed=1, refills_used=1),
    models.Prescription(patient_id=frank.id, doctor_id=dr_chen.id, medication="Oxycodone 5mg",
                         quantity=20, unit_price=1.20, refills_allowed=0, refills_used=0),
    models.Prescription(patient_id=frank.id, doctor_id=dr_chen.id, medication="Ibuprofen 400mg",
                         quantity=40, unit_price=0.15, refills_allowed=2, refills_used=1),
]
db.add_all(prescriptions)
db.commit()
for p in prescriptions:
    db.refresh(p)

# ── Refill order history (matching the refills_used counts above) ─────
refill_orders = [
    models.RefillOrder(prescription_id=prescriptions[1].id, patient_id=bob.id, quantity=60,
                        total_price=24.00, status="approved",
                        created_at=now - timedelta(days=21)),
    models.RefillOrder(prescription_id=prescriptions[2].id, patient_id=carlos.id, quantity=30,
                        total_price=16.50, status="approved",
                        created_at=now - timedelta(days=45)),
    models.RefillOrder(prescription_id=prescriptions[2].id, patient_id=carlos.id, quantity=30,
                        total_price=16.50, status="approved",
                        created_at=now - timedelta(days=15)),
    models.RefillOrder(prescription_id=prescriptions[4].id, patient_id=diana.id, quantity=90,
                        total_price=22.50, status="approved",
                        created_at=now - timedelta(days=60)),
    models.RefillOrder(prescription_id=prescriptions[5].id, patient_id=emily.id, quantity=30,
                        total_price=9.00, status="approved",
                        created_at=now - timedelta(days=10)),
    models.RefillOrder(prescription_id=prescriptions[7].id, patient_id=frank.id, quantity=40,
                        total_price=6.00, status="approved",
                        created_at=now - timedelta(days=5)),
]
db.add_all(refill_orders)
db.commit()

# ── Messages (realistic patient <-> care team threads) ─────────────────
messages = [
    # Alice <-> Dr. Chen
    models.Message(sender_id=alice.id, recipient_id=dr_chen.id,
                    body="Hi Dr. Chen, I got my bloodwork results in the portal. Should I be worried about the cholesterol number?",
                    created_at=now - timedelta(days=8)),
    models.Message(sender_id=dr_chen.id, recipient_id=alice.id,
                    body="Hi Alice, 210 is borderline high but not alarming. Let's try dietary changes first and recheck in 6 months. I've added a note to your chart.",
                    created_at=now - timedelta(days=8, hours=-3)),
    models.Message(sender_id=alice.id, recipient_id=dr_chen.id,
                    body="That's reassuring, thank you! I'll cut back on red meat and see you at the follow-up.",
                    created_at=now - timedelta(days=7)),

    # Bob <-> Dr. Chen
    models.Message(sender_id=bob.id, recipient_id=dr_chen.id,
                    body="My glucose readings have been running a bit high in the mornings lately, around 140-150.",
                    created_at=now - timedelta(days=12)),
    models.Message(sender_id=dr_chen.id, recipient_id=bob.id,
                    body="Thanks for flagging that, Bob. Let's increase your Metformin and recheck your A1c in 3 months. I'll send the updated prescription to the pharmacy.",
                    created_at=now - timedelta(days=11)),

    # Carlos <-> Dr. Osei
    models.Message(sender_id=carlos.id, recipient_id=dr_osei.id,
                    body="My home blood pressure monitor has been showing readings around 145/92 most mornings.",
                    created_at=now - timedelta(days=5)),
    models.Message(sender_id=dr_osei.id, recipient_id=carlos.id,
                    body="That tracks with what we saw on the ambulatory monitor. Keep taking the Lisinopril consistently and let's reassess at your next visit.",
                    created_at=now - timedelta(days=4)),
    models.Message(sender_id=carlos.id, recipient_id=dr_osei.id,
                    body="Will do. Also wanted to confirm - is it okay to start light cardio again?",
                    created_at=now - timedelta(days=4, hours=-2)),

    # Diana <-> Dr. Nair
    models.Message(sender_id=diana.id, recipient_id=dr_nair.id,
                    body="Hi Dr. Nair, just confirming my 20-week scan appointment is still on for next week?",
                    created_at=now - timedelta(days=3)),
    models.Message(sender_id=dr_nair.id, recipient_id=diana.id,
                    body="Yes, confirmed for next week. Please come with a full bladder for better imaging. See you then!",
                    created_at=now - timedelta(days=3, hours=-1)),
    models.Message(sender_id=diana.id, recipient_id=dr_nair.id,
                    body="Perfect, will do. Also the lower back pain has been a bit worse - anything I can do?",
                    created_at=now - timedelta(days=2)),

    # Frank <-> Dr. Chen
    models.Message(sender_id=frank.id, recipient_id=dr_chen.id,
                    body="The oxycodone is helping but I'm almost through the prescription. Post-op pain is still pretty significant.",
                    created_at=now - timedelta(days=2)),
    models.Message(sender_id=dr_chen.id, recipient_id=frank.id,
                    body="Let's transition you to scheduled ibuprofen and see how that manages things - I'd like to avoid extending the opioid course given how well your PT is going.",
                    created_at=now - timedelta(days=1)),

    # Alice <-> pharmacist
    models.Message(sender_id=alice.id, recipient_id=pharm_rao.id,
                    body="Hi, just confirming my Atorvastatin refill is ready for pickup?",
                    created_at=now - timedelta(days=1, hours=-4)),
    models.Message(sender_id=pharm_rao.id, recipient_id=alice.id,
                    body="Yes, it's ready at the front counter whenever you'd like to stop by.",
                    created_at=now - timedelta(hours=20)),
]
db.add_all(messages)
db.commit()

# ── Wearable readings ────────────────────────────────────────────────
wearable_readings = [
    models.WearableReading(patient_id=alice.id, device_id="AW-SERIES7-A1", metric="heart_rate", value=68.0,
                            created_at=now - timedelta(days=1)),
    models.WearableReading(patient_id=alice.id, device_id="AW-SERIES7-A1", metric="heart_rate", value=72.0,
                            created_at=now - timedelta(hours=10)),
    models.WearableReading(patient_id=alice.id, device_id="AW-SERIES7-A1", metric="steps", value=8432.0,
                            created_at=now - timedelta(days=1)),

    models.WearableReading(patient_id=bob.id, device_id="FITB-CHARGE6-B2", metric="blood_pressure", value=132.0,
                            created_at=now - timedelta(days=2)),
    models.WearableReading(patient_id=bob.id, device_id="FITB-CHARGE6-B2", metric="blood_pressure", value=128.0,
                            created_at=now - timedelta(days=1)),
    models.WearableReading(patient_id=bob.id, device_id="FITB-CHARGE6-B2", metric="heart_rate", value=76.0,
                            created_at=now - timedelta(hours=14)),

    models.WearableReading(patient_id=carlos.id, device_id="OMRON-BP7900-C3", metric="blood_pressure", value=145.0,
                            created_at=now - timedelta(days=3)),
    models.WearableReading(patient_id=carlos.id, device_id="OMRON-BP7900-C3", metric="blood_pressure", value=148.0,
                            created_at=now - timedelta(days=2)),
    models.WearableReading(patient_id=carlos.id, device_id="OMRON-BP7900-C3", metric="blood_pressure", value=142.0,
                            created_at=now - timedelta(days=1)),
    models.WearableReading(patient_id=carlos.id, device_id="OMRON-BP7900-C3", metric="blood_pressure", value=139.0,
                            created_at=now - timedelta(hours=8)),

    models.WearableReading(patient_id=diana.id, device_id="AW-SE2-D4", metric="heart_rate", value=88.0,
                            created_at=now - timedelta(days=1)),
    models.WearableReading(patient_id=diana.id, device_id="AW-SE2-D4", metric="steps", value=5210.0,
                            created_at=now - timedelta(days=1)),

    models.WearableReading(patient_id=frank.id, device_id="FITB-INSPIRE3-F5", metric="steps", value=1850.0,
                            created_at=now - timedelta(days=1)),
    models.WearableReading(patient_id=frank.id, device_id="FITB-INSPIRE3-F5", metric="heart_rate", value=74.0,
                            created_at=now - timedelta(hours=12)),
]
db.add_all(wearable_readings)
db.commit()

# ── Appointments ──────────────────────────────────────────────────────
appointments = [
    models.Appointment(patient_id=alice.id, doctor_id=dr_chen.id,
                        scheduled_at=now - timedelta(days=30), reason="Annual physical",
                        status="completed", notes="Routine annual physical, bloodwork ordered."),
    models.Appointment(patient_id=alice.id, doctor_id=dr_chen.id,
                        scheduled_at=now + timedelta(days=150), reason="6-month cholesterol recheck",
                        status="scheduled"),

    models.Appointment(patient_id=bob.id, doctor_id=dr_chen.id,
                        scheduled_at=now - timedelta(days=11), reason="Diabetes management check-in",
                        status="completed", notes="Metformin dosage increased."),
    models.Appointment(patient_id=bob.id, doctor_id=dr_chen.id,
                        scheduled_at=now + timedelta(days=80), reason="A1c recheck",
                        status="scheduled"),

    models.Appointment(patient_id=carlos.id, doctor_id=dr_osei.id,
                        scheduled_at=now - timedelta(days=45), reason="Initial cardiology consultation",
                        status="completed", notes="Started on Lisinopril 20mg."),
    models.Appointment(patient_id=carlos.id, doctor_id=dr_osei.id,
                        scheduled_at=now + timedelta(days=20), reason="Blood pressure medication follow-up",
                        status="scheduled"),

    models.Appointment(patient_id=diana.id, doctor_id=dr_nair.id,
                        scheduled_at=now - timedelta(days=60), reason="First trimester visit",
                        status="completed", notes="Confirmed viable pregnancy, due date established."),
    models.Appointment(patient_id=diana.id, doctor_id=dr_nair.id,
                        scheduled_at=now + timedelta(days=7), reason="20-week anatomy scan",
                        status="scheduled"),

    models.Appointment(patient_id=emily.id, doctor_id=dr_chen.id,
                        scheduled_at=now + timedelta(days=14), reason="Annual physical",
                        status="scheduled"),

    models.Appointment(patient_id=frank.id, doctor_id=dr_chen.id,
                        scheduled_at=now - timedelta(days=5), reason="Post-op wound check",
                        status="completed", notes="Incisions healing well, cleared for continued PT."),
    models.Appointment(patient_id=frank.id, doctor_id=dr_chen.id,
                        scheduled_at=now + timedelta(days=10), reason="PT progress review",
                        status="scheduled"),

    models.Appointment(patient_id=grace.id, doctor_id=dr_chen.id,
                        scheduled_at=now + timedelta(days=25), reason="Annual wellness exam",
                        status="scheduled"),
]
db.add_all(appointments)
db.commit()

# ── SMART-on-FHIR: registered third-party apps ─────────────────────────
oauth_clients = [
    models.OAuthClient(
        client_id="wellness-app-123",
        client_name="ThirdParty Wellness App",
        redirect_uri="https://wellnessapp.example.com/callback",
    ),
    models.OAuthClient(
        client_id="fittrack-sync-456",
        client_name="FitTrack Health Sync",
        redirect_uri="https://fittrack.example.com/oauth/callback",
    ),
    models.OAuthClient(
        client_id="medinsure-claims-789",
        client_name="MedInsure Claims Portal",
        redirect_uri="https://portal.medinsure.example.com/connect/callback",
    ),
]
db.add_all(oauth_clients)
db.commit()

db.close()

print("Seeded 14 users across 4 roles, 18 health records, 8 prescriptions,")
print("6 refill orders, 15 messages, 13 wearable readings, 12 appointments,")
print("and 3 connected OAuth apps.\n")
print("Login credentials (email / password):")
print("  Patients   (Patient123!): alice.patient@medivulnx.com, bob.patient@medivulnx.com,")
print("                            carlos.mendez@medivulnx.com, diana.okafor@medivulnx.com,")
print("                            emily.tran@medivulnx.com, frank.russo@medivulnx.com,")
print("                            grace.kim@medivulnx.com")
print("  Doctors    (Doctor123!):  dr.chen@medivulnx.com, dr.osei@medivulnx.com, dr.nair@medivulnx.com")
print("  Pharmacists(Pharm123!):   pharm.rao@medivulnx.com, pharm.foster@medivulnx.com")
print("  Admins     (Admin123!):   admin@medivulnx.com, jordan.lee@medivulnx.com")
