---
name: secure-coding
description: Org secure-coding checklist. Use when writing or reviewing code that handles secrets, auth, user input, external requests, or persistence — applies the org's required security guardrails.
---

# Secure Coding (Org Standard)

Apply these checks to any code that touches secrets, auth, untrusted input, or I/O.

## Secrets
- Never hardcode credentials. Read from the secrets manager / env, never commit `.env`.
- Do not log secrets, tokens, or full request bodies.

## Input handling
- Validate and bound all external input; prefer allowlists over denylists.
- Parameterize queries; never string-concatenate SQL/shell.

## AuthZ / AuthN
- Enforce authorization at the service boundary, not just the UI.
- Default-deny; require explicit grants.

## Dependencies & supply chain
- Pin versions; prefer first-party/vetted packages.
- Flag any new dependency in the PR description.

## Output / data governance
- Scrub PII from logs and telemetry.
- For AI tooling: keep `OTEL_LOG_USER_PROMPTS=0` unless the data-governance policy explicitly allows prompt capture.

When you finish, briefly note which of these you checked and any that need follow-up.
