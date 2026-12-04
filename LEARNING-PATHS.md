# Guided Learning Paths

These paths move from application orientation to source review and defensive
test planning. They use the local app and fictional seeded data; they do not
require exploit payloads or access to another user's records.

## Before you start

1. Follow the [Quick Start](README.md#quick-start) and keep both services
   bound to loopback.
2. Use a seeded identity from the README's test-account table.
3. Keep notes synthetic. Do not paste real patient information, tokens, or
   credentials into the app, screenshots, or reports.
4. Start with the app and API documentation. Consult [`VULNS.md`](VULNS.md)
   after making your own surface map.

## Beginner — Tour the platform

**Time:** 20–30 minutes

**Activities**

- Sign in with a seeded patient account and identify the visible portal
  sections.
- Browse the account's own seeded records and note the related features.
- Open Swagger UI and group routes by authentication, records, pharmacy,
  messaging, and healthcare integrations.
- Compare the frontend's normal workflow with the corresponding API route.

**Learning outcomes**

- Explain the browser, API, database, and simulated assistant roles.
- Distinguish ordinary functionality from a security claim.
- Describe which identity and synthetic resources a normal workflow uses.

**Completion evidence:** a one-page surface map with route names and normal
user actions; no security test payloads.

## Intermediate — Trace trust boundaries

**Time:** 45–60 minutes

**Activities**

- Trace a normal login and own-record read from frontend code to API route and
  database model.
- Identify where the authenticated principal, object identifier, and
  user-supplied content enter the flow.
- Review the relevant code and write down which authorization or input
  validation decisions should be enforced server-side.
- Draft a test case that describes the expected safe result without sending
  cross-account requests or modifying data.

**Learning outcomes**

- Locate trust boundaries and the code responsible for enforcing them.
- Separate source-level concerns from behavior observed at runtime.
- Write a defensive test expectation with prerequisites and expected result.

**Completion evidence:** a short data-flow diagram and test-case outline.

## Advanced — Build a defensive verification plan

**Time:** 60–90 minutes

**Activities**

- Review source-level trust boundaries in the consent/FHIR, WebSocket, and
  simulated assistant features.
- For each feature, state the resource owner, authority source, and control
  that should prevent an unintended action.
- Create non-destructive regression-test specifications using synthetic
  fixtures. Do not execute exploit payloads or access another account's data.
- Run the existing focused tests and safe readiness check; report exactly
  what they cover and what remains unverified.

**Learning outcomes**

- Prioritize controls by data sensitivity and authority.
- Specify safe negative tests and regression criteria.
- Label source review, baseline checks, and independently observed impacts
  distinctly.

**Completion evidence:** a threat model, defensive control checklist, and
evidence-labeled test plan.

## Keep the lab safe

The advanced path is a design and verification exercise, not authorization
to test other systems. Keep all activity on the local MEDIVULN-X instance.
Avoid destructive actions, unsafe deserialization, code-execution payloads,
external or private-network URL targets, credential attacks, and sensitive
data extraction. The lab's evidence documentation explains which findings
have and have not been independently reproduced.
