# Dev Hub agent guide

- Bind every HTTP server to loopback only.
- Never scan, traverse, index or mutate paths listed under `safety.protected_roots`.
- Never persist chat text, file contents, credentials, tokens, cookies or authorization headers.
- Project manifests and `config.yaml` contain behavior only; credentials belong in `.env`.
- Every registry mutation must acquire the single-writer lock and append an audit event.
- Discovery is read-only and opt-in: discovered directories are candidates, not managed projects.
- Do not execute project-provided commands from the web UI. Runtime actions require a later,
  explicitly approved allowlist design.
- Tests may use synthetic projects, paths and credentials only.
