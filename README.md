# MEDIVULN-X

**An intentionally vulnerable telehealth platform for end-to-end offensive security training**

[![FastAPI](https://img.shields.io/badge/FastAPI-0.115.0-009688)](https://fastapi.tiangolo.com/)
[![Python](https://img.shields.io/badge/Python-3.10%2B-blue)](https://www.python.org/)
[![SQLite](https://img.shields.io/badge/SQLite-3-003B57)](https://sqlite.org/)
[![Purpose](https://img.shields.io/badge/Purpose-Security%20Lab-red)](#scope-and-safety)

MEDIVULN-X is a deliberately insecure, locally hosted electronic health
platform. It combines a realistic web application, REST API, WebSocket
service, SMART-on-FHIR/OAuth2 integration, AI chatbot, and standalone
request-smuggling laboratory.

It is not a collection of isolated demos. Vulnerabilities are embedded in
real application workflows such as record access, pharmacy refills,
password recovery, FHIR consent, AI-assisted record actions, backup restore,
wearable ingestion, and role administration.

> [!CAUTION]
> Run MEDIVULN-X only on an isolated machine or private lab network. It
> contains remote code execution, authentication bypass, cross-patient data
> exposure, unsafe deserialization, and deliberately weak security controls.
> Never expose it to the internet or use real patient or identity data.

---

## Platform at a Glance

| Surface | Purpose | Primary attack areas |
|---|---|---|
| Patient portal | Records, appointments, prescriptions, messages | BOLA, XSS, session security, mass assignment |
| REST API | FastAPI application API | Authentication, authorization, SSRF, injection, rate limits |
| AI assistant | Deterministic RAG and tool-calling simulation | Direct/indirect prompt injection, excessive agency |
| SMART-on-FHIR | OAuth2 authorization and FHIR resources | Consent, redirect URI, scopes, patient context |
| WebSockets | Live notification stream | Origin validation, object authorization |
| Pharmacy | Refills and loyalty rewards | Business logic, concurrency, inventory abuse |
| Standalone network lab | CL.TE request smuggling topology | Request framing mismatch and proxy/backend trust |

The frontend is intentionally simple. The Swagger UI and raw API are the
main testing surfaces:

- Frontend: `http://localhost:3000`
- API and Swagger: `http://localhost:8000/docs`
- OpenAPI JSON: `http://localhost:8000/openapi.json`

The normal app uses one API port (`8000`) and one frontend port (`3000`).
You do not need to start duplicate app instances or reserve extra ports.
The standalone request-smuggling exercise is optional and uses separate
loopback-only ports (`9300` and `9400`).

---

## Lab Dataset

The seed creates a realistic interconnected population:

| Dataset | Count |
|---:|---:|
| Users | 14 |
| Health records | 18 |
| Prescriptions | 8 |
| Refill orders | 6 |
| Messages | 15 |
| Wearable readings | 13 |
| Appointments | 12 |
| OAuth client applications | 3 |

The users include 7 patients, 3 doctors, 2 pharmacists, and 2 administrators.
Seeded records contain fictional clinical narratives, which makes
cross-account findings observable and avoids placeholder-only responses.

Delete `backend/medivulnx.db` before seeding whenever you want a clean,
pristine assessment environment.

---

## Quick Start

### Requirements

- Windows, Linux, or macOS
- Python 3.10 or later
- Two terminal windows
- A browser and an HTTP testing tool such as Burp Suite or `curl`

### Windows setup

```powershell
cd medivuln-x
py -3.10 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r backend\requirements.txt

cd backend
python seed.py
```

If PowerShell blocks environment activation:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
```

### Linux/macOS setup

```bash
cd medivuln-x
python3 -m venv venv
source venv/bin/activate
pip install -r backend/requirements.txt

cd backend
python seed.py
```

### Run the application

Run these commands from the repository root, using one terminal per service.
Keep the API's working directory at `backend`: its SQLite URL is relative to
the current directory, and the seed script creates `backend\medivulnx.db`.

Terminal 1:

```powershell
cd backend
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Terminal 2:

```powershell
cd frontend
python -m http.server 3000
```

Open `http://localhost:3000`.

### Verify the local services

After both servers start, run these safe availability checks in PowerShell:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/v2/health
(Invoke-WebRequest http://127.0.0.1:3000/).StatusCode
```

The API health response should report `"status": "ok"` and the frontend
request should return status `200`. These are startup checks only; they do
not verify or reproduce the intentionally vulnerable behaviors. For the
finding-by-finding evidence status, see the verification section in
[`VULNS.md`](VULNS.md) and Appendix C in the
[consolidated pentest report](<MEDIVULNX Pentest Report..md>).

For one repeatable command that runs the focused backend tests and checks
the expected local API health/docs and frontend endpoints, use a third
terminal from the repository root with the project environment active:

```powershell
python tools\check_readiness.py
```

On Linux/macOS, from the repository root, run:

```bash
python3 tools/check_readiness.py
```

The checker does not start or stop services, submit exploit payloads, or
modify the seeded database. It exits nonzero if a regression test fails or a
service is unavailable/does not match the expected MEDIVULN-X endpoint.
It is a readiness check, not a vulnerability assessment.

Ports `3000` and `8000` are the documented defaults; the frontend currently
targets `http://localhost:8000` in its source. If either port is already in
use, do not launch a second copy on top of the existing service. Stop the
service you started earlier, or deliberately update the frontend API URL and
matching server port before using alternate ports.

To completely reset the environment:

```powershell
# From the repository root. Stop the API server first.
Remove-Item -LiteralPath .\backend\medivulnx.db -ErrorAction SilentlyContinue
Push-Location .\backend
python seed.py
Pop-Location
```

For Linux/macOS, from the repository root:

```bash
# Stop the API server first.
rm -f backend/medivulnx.db
(cd backend && python seed.py)
```

Resetting deletes only the app's local SQLite database at the documented
path, then recreates its ordinary seeded data. Do not delete a database while
the API is running, and do not point the lab at personal or production data.

### Run focused tests

From the `backend` directory, with the project environment active:

```powershell
python -m unittest discover -s tests -v
```

The focused suite currently has three tests: two for password-reset token
handling and one for the normal default mobile-token path. It does not test
the intentional `kid` path traversal or constitute a dynamic retest of every
vulnerability. A passing test run means only those listed tests passed.

The current inventory distinguishes 30 primary entries (29 app findings and
the optional standalone lab) from six excluded notes or observations. Of the
30, 20 have limited current-build behavior checks recorded and 10 lack
exploit-specific confirmation from assistant-run checks. The separate
11-finding document contains author-reported results; only RACE-01 was
independently replayed in the current review. “Limited check” does not mean
every impact or end-to-end attack chain was reproduced. See the evidence
matrix in the [consolidated pentest report](<MEDIVULNX Pentest Report..md>)
before treating a POC as verified.

---

## Test Accounts

Use at least two identities from the same role to test horizontal authorization.

| Role | Email | Password |
|---|---|---|
| Patient | `alice.patient@medivulnx.com` | `Patient123!` |
| Patient | `bob.patient@medivulnx.com` | `Patient123!` |
| Patient | `carlos.mendez@medivulnx.com` | `Patient123!` |
| Patient | `diana.okafor@medivulnx.com` | `Patient123!` |
| Doctor | `dr.chen@medivulnx.com` | `Doctor123!` |
| Pharmacist | `pharm.rao@medivulnx.com` | `Pharm123!` |
| Admin | `admin@medivulnx.com` | `Admin123!` |

Additional seeded identities are documented in [`backend/seed.py`](backend/seed.py)
and [`VULNS.md`](VULNS.md).

---

## Recommended Assessment Method

Do not begin with the answer key. Build a threat model and test the
application as an attacker would.

1. **Enumerate the attack surface**
   - Map Swagger routes and frontend API calls.
   - Identify unauthenticated, patient, doctor, pharmacist, and admin areas.
   - Distinguish main API behavior from the standalone network lab.

2. **Establish multiple identities**
   - Obtain one patient token and at least one second patient token.
   - Test at least one privileged role.
   - Preserve tokens and evidence between test stages.

3. **Apply object-level authorization tests**
   - Request one owned object.
   - Change only the object or user identifier.
   - Compare status code, response body, side effects, and audit behavior.

4. **Follow state and business logic**
   - Trace refill, consent, role-change, reward, reset, and share-link flows.
   - Test whether server state—not client input—is the source of truth.
   - Repeat operations concurrently where state must be atomic.

5. **Test trust boundaries**
   - Identify data entering through upload, URL import, webhook, chat, backup,
     host headers, JWT headers, OAuth parameters, and WebSocket messages.
   - Determine whether untrusted input becomes code, instructions, authority,
     or trusted resource context.

6. **Document the root cause**
   - Name the exact check that is missing or incorrect.
   - Capture request, response, and side-effect evidence.
   - Explain realistic impact and propose a specific remediation.

---

## Finding Families

- Broken authentication and authorization
- Cross-patient health information disclosure
- Mass assignment and privilege escalation
- JWT, refresh-token, MFA, and reset-link weaknesses
- SSRF, unrestricted file upload, and deserialization
- Prompt injection and excessive AI tool permissions
- OAuth redirect, consent, scope, and FHIR patient-context failures
- WebSocket origin validation (CSWSH impact is conditional) and object authorization
- TOCTOU redemption race condition
- Host-header and secondary template-injection flaws
- Request-smuggling demonstration outside the main API
- Audit logging gaps and dependency review candidates

See [`VULNS.md`](VULNS.md) for an organized answer key and exercise
starting points. Use the [consolidated pentest report](<MEDIVULNX Pentest Report..md>)
for the current evidence matrix.

---

## Request Smuggling Lab

The main FastAPI/Uvicorn application does **not** claim to be vulnerable to
HTTP request smuggling. It uses `h11`, which rejects ambiguous conflicting
framing.

The separate laboratory demonstrates CL.TE behavior with a deliberately naive
frontend proxy and backend:

It is optional and not required for the main app. Follow the
platform-specific, three-terminal steps in the standalone
[`backend/smuggling_lab/README.md`](backend/smuggling_lab/README.md). The lab
listens only on `127.0.0.1` ports `9400` (backend) and `9300` (proxy). It is
educational demonstration code, not evidence that Uvicorn or the main API
parser is flawed.

---

## Reporting Template

For every finding, include:

1. Vulnerability name and CWE/OWASP classification
2. Affected endpoint or component
3. Preconditions and required role
4. Exact proof of concept
5. Captured status code or response
6. Security impact on the seeded dataset
7. Root-cause explanation
8. Remediation and verification test

Prefer “the server does not compare `record.owner_id` with
`authenticated_user.id`” over “broken access control.”

---

## Scope and Safety

MEDIVULN-X is for isolated, authorized security research and education.
Do not deploy it as a demonstration, internet-facing service, or container
with host-level privileges. Do not reuse its authentication, CORS,
deserialization, OAuth, template, or AI tool patterns in production.

All names and clinical records are fictional. The application does not
process real patient data.

---

## Stack

- FastAPI 0.115.0
- Uvicorn 0.30.1
- SQLAlchemy 2.0.36
- SQLite
- Pydantic 2.9.0
- python-jose 3.3.0
- Jinja2 3.1.4
- Dependency-free HTML and JavaScript frontend

The stack is intentionally small so that deployment complexity does not
hide the application security decisions that matter.
