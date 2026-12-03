## Agent skills

### Test server middleware

Before configuring PostgreSQL, Redis, MinIO, running integration tests, or deploying, read `docs/deployment/test-server.md`. The user authorized routine project connections to this existing test server. Reuse its services; load app credentials from ignored `.secrets/middleware.env` and run `scripts/infra/check_middleware.py`. Read the document's recovery steps if credentials are missing. Keep secret values out of Git and tool output; preserve existing remote data.

### Issue tracker

Issues and specs live in GitHub Issues for `QIRI2563/agent_project`, via the `gh` CLI. See `docs/agents/issue-tracker.md`.

### Triage labels

Default vocabulary: `bug`, `enhancement`, `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: `GLOSSARY.md` at the root, ADRs in `docs/adr/`. See `docs/agents/domain.md`.

### External peers

`auto` mode: picks the Claude or Codex adapter from host metadata, default models, effort `high`. See `docs/agents/cross-model.json`.
