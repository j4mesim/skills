# Logging

Language-neutral. Go specifics (zerolog, `ReturnAndLogError`): `golang-style`.

## Structured, and formatted elsewhere

- Log **structured events** (key/value fields: `method`, `path`, `status`, `duration_ms`, `err`), never sentences with values interpolated into them.
- **How logs look is a display concern**, not the application's. The app emits structured records; a sink/viewer renders them (a pretty console writer in dev, JSON in production, whatever a log viewer wants). Changing how logs read never touches application code.

## One canonical log line per request

- Each request (RPC, HTTP, CLI command) emits **one** summary line when it finishes, in the style of Stripe's canonical log lines: who, what, outcome, status, duration, key IDs, counts, and the full error chain if it failed.
- Code along the way **adds fields to the request's line** instead of logging its own lines: the logger travels with the request (context), and handlers enrich it. Multiple lines per request scatter the story and multiply volume.
- The **level comes from the outcome**: error for failures that are ours or a dependency's (5xx), info for the caller's (4xx) and for success.
- Middleware writes the line; handlers don't add duplicate per-response logs. A domain diagnostic that adds real context beyond the final line is fine, sparingly.
- Inject the logger; never a global.

## Long-running work is the exception

A WebSocket, stream, worker or job can live for hours; logging only at the end would hide everything. Log per **unit of work** instead:

- one line when the connection/job opens and one when it closes (with totals);
- one canonical line per message, batch or job item, like a request;
- for continuous streams, a periodic summary line (every N minutes or N messages: counts, errors, lag) rather than a line per event.

## Never log

- Secrets, tokens, passwords, credentials in URLs (scrub `://user:pass@`), or personal data beyond what's needed to debug.

## Open

- The cleanest per-language pattern for accumulating fields into the one line (Go: logger in context plus middleware; TypeScript: TBD).
