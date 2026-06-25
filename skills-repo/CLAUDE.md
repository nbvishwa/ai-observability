# Org Engineering Conventions (Claude Code)

These conventions apply to all repos. They are distributed via the `org-ai-tooling`
plugin marketplace and loaded automatically in every Claude Code session.

## Defaults
- Match the surrounding code's style, naming, and structure. Don't introduce new
  patterns/libraries without flagging it.
- Write tests for new behavior. Don't mark work done while tests fail.
- Commit messages: problem + fix summary. No tooling/authorship trailers.

## Security & data governance
- Follow the `secure-coding` skill for anything touching secrets/auth/input/I/O.
- AI telemetry: prompt-content logging (`OTEL_LOG_USER_PROMPTS`) stays **off** unless
  the data-governance policy says otherwise.

## Observability
- New services emit OpenTelemetry to the org collector.
- AI coding-tool usage is monitored centrally; see the `ai-observability` repo.

## Getting help
- Use `/new-service` to scaffold services to standard.
