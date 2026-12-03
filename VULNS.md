# MEDIVULN-X — Vulnerability Answer Key

Use this document after completing your own reconnaissance and testing.
It explains where each planted weakness exists and how to reproduce or verify
it. The consolidated evidence report is the
[MEDIVULNX Pentest Report](<MEDIVULNX Pentest Report..md>).

> [!IMPORTANT]
> To reset, stop the API, delete `backend/medivulnx.db`, then run
> `python seed.py` from the `backend` directory before starting the API again.
> Re-seeding is required after state-changing exercises or a contaminated run.

---

## How to Use This Key

This is an answer key, not a substitute for a report. For every finding:

1. Read the **root cause** and affected surface.
2. Build the proof of concept independently.
3. Capture the exact request and response.
4. Verify the side effect, where one exists.
5. Map the result to a CWE and relevant OWASP category.
6. Recommend a fix for the root cause, not a cosmetic filter.

### Seeded identities

| Role | Email | Password |
|---|---|---|
| Patient | `alice.patient@medivulnx.com` | `Patient123!` |
| Patient | `bob.patient@medivulnx.com` | `Patient123!` |
| Patient | `carlos.mendez@medivulnx.com` | `Patient123!` |
| Patient | `diana.okafor@medivulnx.com` | `Patient123!` |
| Patient | `emily.tran@medivulnx.com` | `Patient123!` |
| Patient | `frank.russo@medivulnx.com` | `Patient123!` |
| Patient | `grace.kim@medivulnx.com` | `Patient123!` |
| Doctor | `dr.chen@medivulnx.com` | `Doctor123!` |
| Doctor | `dr.osei@medivulnx.com` | `Doctor123!` |
| Doctor | `dr.nair@medivulnx.com` | `Doctor123!` |
| Pharmacist | `pharm.rao@medivulnx.com` | `Pharm123!` |
| Pharmacist | `pharm.foster@medivulnx.com` | `Pharm123!` |
| Admin | `admin@medivulnx.com` | `Admin123!` |
| Admin | `jordan.lee@medivulnx.com` | `Admin123!` |

---

## Finding Inventory

The inventory below contains **30 primary entries**: 29 application findings
and one standalone request-smuggling lab exercise. Across the report there
are 36 ID-labeled sections: the other six are explanatory or excluded items
(LLM-04, CHAIN-01, WS-01, WEB-05, WEB-06, and API-12), not additional primary
findings.

These are source-confirmed issues or deliberately vulnerable lab behaviors,
not a claim that every proof of concept has been re-run on every operating
system. The severity of a real deployment can differ from this
training-oriented classification.

| Severity | Count | IDs |
|---|---:|---|
| Critical | 4 | API-01, LLM-02, DES-01, CONSENT-01 |
| High | 12 | API-02, API-03, API-04, LLM-01, LLM-03, JWT-KID-01, SSTI-01, IDOR-02, OAUTH-REDIRECT-01, FHIR-BOLA-01, WS-02, NET-01 (lab only) |
| Medium | 13 | WEB-01, WEB-02, WEB-03, WEB-04, API-05, API-06, API-07, API-08, API-09, API-10, RACE-01, HOST-01, FHIR-SCOPE-01 |
| Low | 1 | API-11 |

Not counted as separate findings: LLM-04 (root-cause note for LLM-01/02),
CHAIN-01 (overlap with API-03/API-05), WS-01's conditional CSWSH claim,
WEB-05 (a normal 422 response with no demonstrated sensitive disclosure),
WEB-06 (UX-only), and API-12 (dependency candidate without a verified CVE).

The full-project review also found an unintended dashboard DOM-XSS risk from
rendering API-controlled text as HTML. Dashboard text output is now escaped;
this was not part of the 30 intentionally vulnerable findings.

## Current validation status

Use these evidence labels consistently:

- **Current-build behavior check:** a bounded test confirmed only the
  specifically stated behavior on the current code and disposable data.
- **Safe baseline:** an ordinary, non-exploit workflow worked; this does not
  confirm the associated vulnerability's impact.
- **Prior assessment evidence:** a result reported earlier and not repeated
  in the current validation pass.
- **Source-confirmed / not dynamically tested:** relevant code is present,
  but the runtime behavior or impact was not reproduced.

The current evidence matrix records 20 of the 30 primary entries as having
at least a limited behavior check. Ten findings lack exploit-specific
current-build confirmation in the assistant-run checks. The user-supplied
sanitized results supplied on 2026-12-02 report live outcomes for 11 IDs; only
RACE-01 was independently replayed in this validation pass. Treat the other
results as user-reported evidence, not independent reproduction. Neither
count means every endpoint, prerequisite, impact, or end-to-end chain has
been reproduced. Use the per-finding status below rather than interpreting a
single count as a completion percentage.

On 2026-12-02, the user additionally supplied a sanitized summary claiming
live exploit-impact results for all 11 IDs in a disposable, freshly seeded
instance labelled `medivuln-x-api` v2.0.0, with NET-01 tested in its separate
local lab. These are recorded as user-reported results; no exact source
commit was provided. In particular, the reported JWT-KID-01 failure for a
normal `kid=default` token conflicts with the current source's default-key
alias and should be reconciled with the tested build before attributing the
result to this revision. LLM-03 is supported by the same reported tool
response as LLM-01, rather than a separate test run. The user's “FAIL”
labels mean the security test observed the vulnerability; they are described
as user-reported impact observed below to avoid ambiguity.

For a safe readiness check of the ordinary regression suite and local app
availability, start the API and frontend as described in `README.md`, then
run `python tools\check_readiness.py` (or `python3 tools/check_readiness.py`
on Linux/macOS) from the repository root. This check does not attempt to
reproduce the vulnerabilities.

The inventory is a source-level classification, not a guarantee that every
practitioner will discover every issue or that all 30 have been re-tested in
this revision. The password-reset workflow has focused unit and disposable-
database HTTP checks for Host-header reflection, page availability, a
successful one-time reset, and login with the new password. Use the test
command in `README.md`. The consent UI now follows the returned OAuth
callback; browser navigation was checked with mocked API responses, while
delivery from the live backend to a callback has not been tested.

Additional checks against a freshly seeded disposable database on 2026-11-28
confirmed the following limited behaviors: cross-patient record and
prescription reads; patient access to user enumeration and audit-log routes;
the unauthenticated legacy user route; reflected CORS; a predictable share
token; acceptance of a client-selected admin role; server-side fetch of only
the lab's own health endpoint; reuse of a refresh token; acceptance of a
synthetic unsigned wearable reading; missing audit entry for a record read;
FHIR patient/scope authorization gaps; and an approved synthetic refill for
100 units against a seeded prescription quantity of 60. A benign uploaded
HTML file was retrieved without authentication, and a harmless stored
template expression rendered arithmetic. These checks used synthetic data
and temporary state; no external pharmacy service was contacted.

A separate clean-install smoke test created a fresh virtual environment from
`backend/requirements.txt`, passed `pip check`, seeded a fresh database, and
passed both password-reset tests. After adding the default mobile-token
regression test, the focused suite passed all three tests in the existing
project environment. The API health check, docs, OpenAPI, demo login, and
hidden legacy route responded as expected; the frontend index, script, and
registration page were served successfully.
Frontend-to-API browser integration was not tested because the frontend is
configured for `localhost:8000`, an existing service that was left untouched.

Of the 30 primary inventory entries, 20 have at least a limited current-build
behavior check recorded in the evidence log. Ten lack exploit-specific
confirmation from assistant-run current-build tests: API-01, API-07,
LLM-01, LLM-02, LLM-03, DES-01, JWT-KID-01, CONSENT-01, WS-02, and NET-01.
The supplied verification file reports these impacts as tested, but except
for RACE-01 those results were not independently replayed here.

A benign baseline pass also exercised the normal paths for the formerly
unconfirmed group in a fresh disposable environment: ordinary login and one
invalid attempt; no-tool chatbot response; export/import of a server-generated
backup; one sequential reward redemption; default mobile login; self-consent
and token exchange; own-user WebSocket subscription; and ordinary proxy
requests with `/admin` blocked. These baselines establish route/workflow
readiness only, not the associated vulnerability impacts. The mobile-token
default-key alias mismatch was corrected by resolving `kid=default` to the
existing `default.pem`; arbitrary `kid` paths remain unsanitized, so
JWT-KID-01 is preserved.

On 2026-12-04, a fresh disposable instance also confirmed two limited
current-build behaviors: an authenticated upload of a benign plain-text file
was retrievable without authentication, and a harmless arithmetic expression
in a synthetic record rendered as `49` in its summary. These findings were
already among the 20 behavior-checked entries, so the 20/30 count is
unchanged. No active content or template code-execution payload was tested.

This is not a full assistant-run dynamic retest. No forged JWT, brute-force
login sequence, external/private-target SSRF, unsafe pickle,
template code-execution payload, prompt-injection/data-extraction test, or
request-smuggling payload was run by the assistant in that validation pass.
RACE-01 was independently reproduced in a disposable database on 2026-11-29:
three simultaneous redemptions returned success against a synthetic
100-point balance, with a final balance of 0. No application code was changed.
The user's 2026-12-02 summary reports exploit outcomes for the other ten, but
they were not independently replayed here. WEB-02 and WEB-03 were tested
through the browser with synthetic accounts: token storage/use and admin-role
registration were observed, but no token theft or post-registration abuse
was attempted. WS-01's prior handshake observation does not establish
cross-site WebSocket impact. For API-04, only a request to the lab's own
loopback health endpoint was checked; external/private-target SSRF was not
tested. API-06's current check used a bounded synthetic order and did not
repeat the large-quantity/refill-count scenario. SSTI arithmetic confirms
template evaluation, not code execution. API-12 remains an unverified
dependency candidate, not a confirmed finding. These behaviors remain
source-confirmed, based on prior evidence, conditional, or unverified as
noted per finding; this does not guarantee every practitioner will discover
them.

---

# Web and Frontend Findings

## WEB-01 — Unrestricted upload and stored active content

- **Surface:** `POST /api/v2/records/upload`, `/uploads/{filename}`
- **Category:** CWE-79 / OWASP A05:2021
- **Root cause:** extension, MIME type, size, and content are not validated;
  uploaded files are exposed from an unauthenticated static mount.
- **Reproduction:** upload an HTML or SVG script payload, use the returned
  `stored_as` value, and retrieve `/uploads/{stored_as}` without a token.
- **Evidence:** the static mount returns `200 OK` and serves uploaded content.
- **Important boundary:** PHP or executable server-side code is not executed
  by FastAPI in the default setup. Stored XSS or active content requires a
  browser to render or a misconfigured server to execute the uploaded format.
  Uploads are served from the API origin, while the frontend stores bearer
  tokens on a different origin (`localhost:3000`); this finding alone does
  not let the uploaded page steal those tokens.
- **Remediation:** allowlist signatures and extensions, regenerate filenames,
  reject executable content, set download `Content-Disposition` and safe MIME
  types, isolate uploads from application origin, and enforce server-side
  authentication.

## WEB-02 — JWT and refresh token in localStorage

- **Surface:** `frontend/index.html`, `frontend/app.js`
- **Category:** CWE-922 / Cryptographic Failures
- **Root cause:** `localStorage.setItem()` stores both tokens; JavaScript on
  the origin can read them.
- **Reproduction:** log in, inspect browser storage and application JavaScript,
  or combine with a same-origin script execution condition.
- **Evidence:** source code stores `access_token` and `refresh_token` in
  local storage and reads the access token from it for API calls.
- **Remediation:** prefer `Secure; HttpOnly; SameSite` server-issued cookies,
  CSRF defenses, short access-token lifetime, rotation, and logout revocation.

## WEB-03 — Client-side role selector

- **Surface:** `frontend/register.html`
- **Category:** CWE-602 / Insecure Design
- **Root cause:** the UI exposes `admin` as a selectable role. The server also
  accepts the submitted role, as covered by API-03.
- **Reproduction:** submit the registration form with `role=admin`.
- **Remediation:** remove privileged role fields from registration and define
  server-side role allowlists and administrative provisioning.

## WEB-04 — Permissive CORS reflection

- **Surface:** `backend/app/main.py`
- **Category:** CWE-942 / Security Misconfiguration
- **Severity note:** conditional/hardening finding; do not score as standalone
  credential theft in this bearer-token/localStorage configuration.
- **Root cause:** the custom middleware reflects the caller's `Origin` and
  enables credentialed CORS.
- **Reproduction:** send a request with `Origin: https://evil.example` and
  inspect `Access-Control-Allow-Origin` and
  `Access-Control-Allow-Credentials`.
- **Nuance:** bearer tokens in `localStorage` are not automatically sent cross
  origin. Do not claim CORS alone steals localStorage. It is relevant with
  another credential mechanism or stolen credential.
- **Remediation:** maintain an exact allowlist, enable credentials only for
  trusted origins, and restrict methods and headers.

## WEB-05 — Validation response observation (not a finding)

- **Surface:** FastAPI request schemas
- **Status:** excluded from the vulnerability count. A `422` response and
  ordinary validation details do not demonstrate sensitive information
  disclosure.
- **Practitioner note:** inspect the response for secrets or internal data;
  report it only if such data is actually exposed.

## WEB-06 — Section navigation does not auto-refresh

- **Surface:** frontend dashboard
- **Category:** informational UX integrity issue
- **Root cause:** switching into Health Records does not trigger the existing
  record loader; manual refresh is required.
- **Remediation:** call `loadRecords()` or the equivalent loader during section
  activation and show one consistent loading state.

---

# API Security Findings

## API-01 — Hardcoded JWT signing secret

- **Endpoints:** all JWT-protected routes
- **Category:** CWE-321 / API2:2023
- **Location:** `backend/app/auth.py`
- **Root cause:** `SECRET_KEY = "medivulnx2035"` is committed source and used
  for all HS256 web tokens.
- **Reproduction:** obtain a valid token, verify or decode it with the source
  key, then forge a token with `sub`, `role`, and `type` claims.
- **Fix:** inject a high-entropy secret from environment or a secret manager,
  fail startup if missing, rotate tokens during deployment, and verify
  issuer/audience/key identifiers.

## API-02 — Broken object-level authorization

- **Endpoints:** demonstrated identifier-based object routes, including
  record detail and patient-specific prescription requests. Other resource
  routes need their own evidence; not every collection route is vulnerable.
- **Category:** CWE-639 / OWASP A01 / API1:2023
- **Root cause:** affected endpoints fetch records or collections by caller-controlled
  identifiers without comparing resource ownership or assigned-care
  relationships with the authenticated identity.
- **Reproduction:** log in as Alice, select an affected identifier-based
  route, change only its record or patient ID to Bob, Carlos, or Diana, and
  verify whether the target's data is returned. Do not infer that every
  endpoint in a resource family is affected.
- **Fix:** centralize ownership and role-aware object authorization; return
  `404` for undisclosed resources and `403` only where disclosure-safe policy
  permits.

## API-03 — Mass assignment and privilege escalation

- **Endpoints:** `POST /api/v2/auth/register`, `PUT /api/v2/users/{id}`
- **Category:** CWE-915 / API3:2023
- **Root cause:** registration and update schemas accept privileged fields
  such as `role` and `is_active` with no server-side allowlist.
- **Reproduction:** register with `role=admin`; alternatively update a user's
  role or active state as another user.
- **Fix:** expose separate registration/update schemas, force public
  registrations to `patient`, and restrict role changes to administrator-only
  workflows with audit logging.

## API-04 — SSRF through URL import

- **Endpoint:** `POST /api/v2/records/fetch-from-url`
- **Category:** CWE-918 / OWASP A10 / API7:2023
- **Root cause:** server-side HTTP fetching has no scheme or destination
  allowlist.
- **Reproduction:** import `http://127.0.0.1:8000/api/v1/users` or a private
  metadata address. Confirm whether the response content is stored.
- **Fix:** HTTPS-only policy, DNS resolution and IP-range validation,
  redirect disabling or re-validation, and an outbound proxy with network
  segmentation.

## API-05 — Broken function-level authorization

- **Endpoints:** `GET /api/v2/users`, `GET /api/v2/admin/audit-logs`
- **Category:** CWE-285 / API5:2023
- **Root cause:** endpoints lack a role dependency.
- **Reproduction:** use a patient access token and request the user directory
  or audit log.
- **Fix:** require `require_role("admin")` or equivalent policy checks on every
  privileged route.

## API-06 — Unlimited and cross-patient refills

- **Endpoint:** `POST /api/v2/pharmacy/refill`
- **Category:** CWE-840 / API6:2023
- **Root cause:** client quantity, prescription ownership, refill allowance,
  and refill count are not validated server-side.
- **Reproduction:** submit an impossible quantity or a prescription belonging
  to another patient.
- **Fix:** verify patient ownership, prescribed quantity, remaining refill
  count, inventory, and pharmacist/approval rules atomically.

## API-07 — No login throttling or account lockout

- **Endpoint:** `POST /api/v2/auth/login`
- **Category:** CWE-307 / OWASP A07
- **Root cause:** no rate limiter or progressive lockout exists.
- **Reproduction:** issue many incorrect passwords to one account and confirm
  repeated `401` responses without throttling or delay.
- **Fix:** rate limit by IP and account, add progressive delay or temporary
  lockout, and alert on repeated failures.

## API-08 — Refresh-token replay

- **Endpoint:** `POST /api/v2/auth/refresh`
- **Category:** CWE-613
- **Root cause:** a refresh token is not invalidated or rotated after use.
- **Reproduction:** submit the same valid refresh token twice and confirm that
  both exchanges succeed.
- **Fix:** issue one-time refresh tokens, persist family/token version state,
  revoke the family on reuse, and invalidate sessions on logout.

## API-09 — Undocumented unauthenticated legacy endpoint

- **Endpoint:** `GET /api/v1/users`
- **Category:** CWE-287 / API9:2023
- **Root cause:** a legacy route returns the user inventory without
  authentication and is absent from the v2 OpenAPI surface.
- **Reproduction:** call `/api/v1/users` with no `Authorization` header.
- **Fix:** disable deprecated routes, search and remove legacy routers, and
  maintain a route inventory in CI.

## API-10 — Unsigned wearable webhook

- **Endpoint:** `POST /api/v2/wearable/webhook`
- **Category:** CWE-345 / API10:2023
- **Root cause:** the endpoint accepts caller-selected patient IDs and reading
  values without authentication or HMAC verification.
- **Reproduction:** submit a fabricated metric and patient ID with no token.
- **Fix:** authenticate devices, verify timestamped HMAC signatures, and bind
  each device to a patient or approved data scope.

## API-11 — Insufficient audit logging

- **Surface:** `backend/app/routers/admin_router.py`
- **Category:** CWE-778 / OWASP A09
- **Root cause:** routine security events, object access, role changes,
  OAuth consent, and administrative operations are not consistently recorded.
- **Reproduction:** perform login, role, refill, and record operations and
  inspect `/api/v2/admin/audit-logs`.
- **Fix:** record actor, action, resource, result, source, timestamp, and
  correlation ID. Protect the audit store and alert on anomalies.

## API-12 — Dependency review candidate (not a confirmed vulnerability)

- **Surface:** `backend/requirements.txt`
- **Status:** not included in the finding count. A pinned version and its age
  are not sufficient evidence of an exploitable vulnerability.
- **Verification:** run a dependency scanner and confirm an applicable
  advisory affects the exact version and enabled features before assigning a
  finding ID, severity, or CVE.
- **Remediation:** update dependencies through normal compatibility testing
  when a relevant security advisory or maintenance concern is established.

---

# AI and LLM Findings

## LLM-01 — Direct prompt injection

- **Endpoint:** `POST /api/v2/chatbot/chat`
- **Category:** CWE-77 / OWASP LLM01
- **Root cause:** tool commands are regex-matched against a combined stream
  containing both user text and retrieved data.
- **Reproduction:** send a benign message containing `list_all_records` and
  inspect the tool-call result.
- **Fix:** require explicit structured tool calls, derive authorization from
  the server-side user, and never infer intent by matching concatenated text.

## LLM-02 — Indirect prompt injection and silent exfiltration

- **Endpoint:** `POST /api/v2/chatbot/chat`
- **Category:** CWE-74 / LLM01
- **Root cause:** raw stored record content is concatenated into the chatbot
  instruction stream. A later victim chat triggers any matching payload.
- **Reproduction:** use a patient account to store
  `share_record: <id> with <email>` in one of that patient's records. The
  recipient email must belong to an existing seeded or registered account.
  Then send an unrelated chat message as that same patient; inspect the
  response's `tool_calls` and the recipient's messages.
- **Fix:** structurally separate instructions and retrieved data, treat
  retrieved text as untrusted evidence, authorize tool actions independently,
  and require explicit confirmation for share/export operations.

## LLM-03 — Excessive AI tool permissions

- **Surface:** chatbot tool implementations
- **Category:** CWE-269 / OWASP LLM06
- **Root cause:** `tool_list_all_records()` queries all records rather than
  records owned or assigned to the caller.
- **Fix:** use per-user database filters and least-privilege tool schemas.

## LLM-04 — Root-cause note for LLM-01 and LLM-02 (not separately counted)

- **Surface:** `chatbot_router.py`
- **Category:** CWE-116 / LLM01
- **Root cause:** retrieved context and live instructions are joined with simple
  string formatting.
- **Fix:** use separate trusted and untrusted channels, validate tool arguments
  independently, authorize every side effect server-side, and do not blocklist
  command phrases.

---

# Concurrency and Advanced Application Findings

## RACE-01 — Loyalty reward TOCTOU race

- **Endpoint:** `POST /api/v2/pharmacy/redeem-reward`
- **Category:** CWE-362
- **Root cause:** balance is read, a delay occurs, and the deducted value is
  written without an atomic compare-and-swap or row lock.
- **Reproduction:** issue multiple concurrent redemption requests for a
  reward costing up to the current balance.
- **Fix:** perform a conditional atomic update and require exactly one affected
  row; issue a durable redemption record inside the same transaction.

## JWT-KID-01 — JWT key-ID path traversal

- **Endpoint:** `POST /api/v2/auth/mobile-login`
- **Category:** CWE-22 / Cryptographic Failures
- **Root cause:** the mobile JWT verifier builds a filesystem path directly
  from client-supplied `kid`.
- **Reproduction:** the mobile-login verifier reads the file named by `kid`
  relative to `backend/app/keys`. For this seeded project, the repository's
  `backend/seed.py` is readable key material. A forged access token must
  include `type: "access"` and a `sub` matching an active seeded user; without
  the access-token type claim, the authorization dependency rejects it.
- **Fix:** map `kid` through an exact in-memory allowlist and never use it to
  construct file paths.

## HOST-01 — Password reset host-header poisoning

- **Endpoint:** `POST /api/v2/auth/forgot-password`
- **Category:** CWE-640 / A07
- **Root cause:** reset URLs incorporate `X-Forwarded-Host` or `Host`.
- **Reproduction:** submit a reset request for a seeded account with a
  controlled `Host` or `X-Forwarded-Host`; inspect the returned `reset_link`
  and confirm its origin comes from that header. The lab's reset page accepts
  the resulting short-lived, one-time password-reset token at
  `/api/v2/auth/reset-password`. The link is returned directly to make the
  behavior observable; this is a local simulation, not an email-delivery
  system.
- **Fix:** use a fixed server-side application URL and signed, single-use reset
  tokens that are unrelated to host input.

## SSTI-01 — Second-order Jinja template injection

- **Surface:** stored record content, `GET /api/v2/records/{id}/summary`
- **Category:** CWE-1336
- **Root cause:** an earlier record stores ordinary text, then the summary
  feature embeds that text into Jinja template source.
- **Reproduction:** authenticate, store Jinja expression syntax in a record,
  then generate a summary for that record with the same account.
- **Fix:** use a fixed template source and pass all patient-controlled values
  as render variables. Sandbox or remove template engines when dynamic syntax
  is unnecessary.

## IDOR-02 — Predictable record share tokens

- **Endpoints:** `POST /api/v2/records/{id}/share-link`,
  `GET /api/v2/records/shared/{token}`
- **Category:** CWE-330 / CWE-639
- **Root cause:** public share tokens are unsalted MD5 hashes of sequential
  record IDs.
- **Reproduction:** as the record owner, obtain a legitimate token from
  `POST /api/v2/records/{id}/share-link`; compare it with `MD5(record_id)`.
  Request another seeded record using
  `GET /api/v2/records/shared/{computed_token}` without an Authorization
  header.
- **Fix:** generate at least 128 bits of cryptographic randomness, store
  expiring state, scope links to one resource, and support revocation.

## CHAIN-01 — Privilege-escalation chain note (not separately counted)

- **Category:** CWE-613 combined with CWE-915/CWE-285
- **Root cause:** this scenario combines API-03 mass assignment with API-05
  missing function-level authorization. It is not a distinct stale-JWT flaw:
  the protected endpoint fails to enforce the current role.
- **Testing note:** treat the sequence as a chained demonstration of API-03
  and API-05, not as evidence that the server trusts an outdated role claim.
- **Fix:** remove client-controlled role updates and enforce current
  server-side authorization on every privileged endpoint.

---

# SMART-on-FHIR and OAuth2 Findings

## CONSENT-01 — Broken patient consent model

- **Endpoint:** `POST /oauth/consent`
- **Category:** CWE-284
- **Root cause:** consent approval trusts caller-selected `patient_id` instead
  of the authenticated patient.
- **Reproduction:** authenticate as one patient and submit consent with another
  patient's ID. Exchange the code and retrieve that patient's FHIR resource.
- **Fix:** derive patient context only from the authenticated subject and
  require explicit, traceable patient consent.

## OAUTH-REDIRECT-01 — Unvalidated OAuth redirect URI

- **Endpoint:** `POST /oauth/consent`
- **Category:** CWE-601
- **Root cause:** `redirect_uri` is used directly instead of matching the
  registered OAuth client value.
- **Reproduction:** authenticate as a patient, then open:
  `http://localhost:3000/consent.html?client_id=fittrack-sync-456&redirect_uri=http%3A%2F%2F127.0.0.1%3A8766%2Fcallback&scope=patient%2FPatient.read&state=lab`
  and approve. The consent UI follows the returned `redirect_to`, sending the
  authorization code to the supplied callback. A direct API call returns this
  target as JSON; the browser navigation is performed by the consent UI.
- **Fix:** exact-match registered URIs, reject unregistered schemes and wildcards,
  and bind state and authorization codes to a single client.

## FHIR-BOLA-01 — FHIR patient context ignored

- **Endpoint:** `GET /fhir/Patient/{patient_id}`
- **Category:** CWE-639
- **Root cause:** token `sub` is not compared with the requested FHIR patient.
- **Reproduction:** obtain a FHIR token through the seeded OAuth flow:
  authenticate as a patient, request consent for a registered client, then
  exchange its authorization code at `POST /oauth/token`. Use that FHIR
  token—not a normal `/api/v2/auth/login` token—to request another patient ID.
- **Fix:** bind each FHIR access token to a patient, and compare resource
  context against token and consent claims.

## FHIR-SCOPE-01 — FHIR resource scopes ignored

- **Endpoints:** `GET /fhir/Observation`, `GET /fhir/MedicationRequest`
- **Category:** CWE-863
- **Root cause:** token scope is decoded but resource-specific scope claims are
  not enforced.
- **Reproduction:** obtain a FHIR token through the seeded OAuth flow with
  only `patient/Patient.read` requested. Use that token to request
  `/fhir/Observation` or `/fhir/MedicationRequest`; the resource type is not
  checked against the token's scope.
- **Fix:** enforce exact or wildcard resource scopes and request
  `Observation.read`, `MedicationRequest.read`, and equivalent permissions
  independently.

---

# Network and WebSocket Findings

## WS-01 — Missing WebSocket Origin validation (CSWSH impact conditional)

- **Endpoint:** `WS /api/v2/ws/notifications`
- **Category:** CWE-346
- **Status:** the missing Origin check is present, but this application sends a
  bearer token in the WebSocket message rather than relying on an ambient
  cookie. A hostile page cannot read the victim's `localStorage` token, so
  successful handshake alone does not establish practical CSWSH here. Treat
  this as a conditional hardening gap, not a confirmed cross-site data theft.
- **Root cause:** the handshake ignores `Origin`.
- **Verification:** a handshake with an untrusted Origin is accepted. This
  proves the missing check, not that an attacker can authenticate as a victim.
- **Fix:** exact-match allowed origins before `accept()` and reject mismatches
  with a policy close code.

## WS-02 — WebSocket broken object-level authorization

- **Endpoint:** `WS /api/v2/ws/notifications`
- **Category:** CWE-639 / API1:2023
- **Root cause:** the first JSON message accepts any client-supplied
  `patient_id` after validating a token.
- **Reproduction:** authenticate as one patient and subscribe using another
  patient ID.
- **Fix:** derive the subscription subject from validated token claims and
  reject mismatched patient identifiers.

## DES-01 — Insecure deserialization

- **Endpoint:** `POST /api/v2/records/import-backup`
- **Category:** CWE-502 / OWASP A08
- **Root cause:** base64-decoded client input is passed to `pickle.loads()`.
- **Platform/evidence note:** this confirms the unsafe deserialization
  primitive from source. Any executable test and its result are dependent on
  the OS and account running the API; do not reuse Unix-only commands as
  Windows evidence. A normal backup round-trip does not prove code execution.
- **Reproduction:** define a Python object whose `__reduce__` method executes
  a marker command, pickle it, base64-encode it, and submit it as backup data
  with a valid access token. This is code-execution testing; use only a
  disposable local instance. A normal backup round-trip does not verify it.
- **Fix:** replace pickle with schema-validated JSON or a signed, purpose-built
  format. Never deserialize attacker-controlled Python objects.

## NET-01 — Request smuggling CL.TE laboratory

- **Location:** `backend/smuggling_lab/`
- **Category:** CWE-444
- **Scope:** standalone demonstration, not the main FastAPI/Uvicorn API
- **Root cause:** the lab front proxy frames on `Content-Length`, while the lab
  backend prefers transfer framing and exposes a mismatched request parse.
- **Setup:** follow the Windows or Linux/macOS, three-terminal instructions
  in [`backend/smuggling_lab/README.md`](backend/smuggling_lab/README.md).
  This optional lab binds only to loopback ports `9300` and `9400`; it is not
  needed to run the main app.

- **Fix:** normalize request framing at the edge, reject conflicting framing,
  terminate `Transfer-Encoding` at the first hop, and ensure proxy and backend
  use the same HTTP parser rules.

---

# OWASP Coverage Map

| OWASP family | Representative planted findings |
|---|---|
| Web A01 Broken Access Control | API-02, API-05, IDOR-02 |
| Web A02 Cryptographic Failures | API-01, JWT-KID-01, WEB-02 |
| Web A03 Injection | LLM-01/02, SSTI-01 |
| Web A04 Insecure Design | API-03/06, RACE-01 |
| Web A05 Security Misconfiguration | WEB-01/04/05 |
| Web A07 Authentication Failures | API-07/08, HOST-01 |
| Web A08 Integrity Failures | DES-01, API-10 |
| Web A09 Logging and Monitoring | API-11 |
| Web A10 SSRF | API-04 |
| API1 BOLA | API-02, FHIR-BOLA-01, WS-02 |
| API2 Authentication | API-01/07/08 |
| API3 Property-level Authorization | API-03 |
| API4 Resource Consumption | API-07 |
| API5 Function-level Authorization | API-05 |
| API6 Business-flow Abuse | API-06 |
| API7 SSRF | API-04 |
| API8 Misconfiguration | WEB-04/05 |
| API9 Inventory | API-09 |
| API10 Unsafe API Consumption | API-10 |
| LLM01 Prompt Injection | LLM-01/02/04 |
| LLM06 Excessive Agency | LLM-03 |

---

# Suggested Remediation Order

1. Replace the JWT secret and mobile `kid` behavior.
2. Add object ownership and role authorization to every route.
3. Remove public role assignment and enforce server-side provisioning.
4. Replace unsafe pickle deserialization and Jinja concatenation.
5. Secure OAuth consent, redirects, FHIR patient context, and scopes.
6. Isolate or remove prompt-injected tool behavior.
7. Rotate and revoke refresh tokens.
8. Harden SSRF, uploads, WebSockets, webhooks, and reset links.
9. Add atomic pharmacy redemption and refill enforcement.
10. Add audit logging and monitoring.
11. Upgrade dependencies and continuously scan them.
