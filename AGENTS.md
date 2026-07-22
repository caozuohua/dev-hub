# Dev Hub agent guide

- Bind every HTTP server to loopback only (`127.0.0.1`, `localhost`, `[::1]`).
- Never scan, traverse, index or mutate paths listed under `safety.protected_roots`.
- Never persist chat text, file contents, credentials, tokens, cookies or authorization headers.
- Project manifests and `config.yaml` contain behavior only; credentials belong in `.env`.
- Every registry mutation must acquire the single-writer lock (Windows: `msvcrt.locking`; POSIX: `fcntl.flock`) and append an audit event with `target_hash` (SHA-256 of the resolved path) but without the raw path.
- Discovery is read-only and opt-in: discovered directories are candidates, not managed projects.
- Do not execute project-provided commands from the web UI. Runtime actions require a later,
  explicitly approved allowlist design.
- Health checks are only performed against loopback addresses; non-loopback targets must return `state: blocked`.
- Tests may use synthetic projects, paths and credentials only.
- The web server rejects all POST requests with `405 Method Not Allowed`.
- Settings are validated by Pydantic v2 on load; the JSON Schema in `schemas/project-v1.schema.json` provides editor hints only and does not replace runtime validation.
