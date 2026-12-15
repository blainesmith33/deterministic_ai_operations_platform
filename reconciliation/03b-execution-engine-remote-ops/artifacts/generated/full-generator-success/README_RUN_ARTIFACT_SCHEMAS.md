# Run Artifact Schemas (v1.0)

These schemas define the **authoritative** on-disk run directory contract:

```
data/runs/<run_id>/
  metadata.json
  plan.json
  approvals.json
  transcript.log
  events.jsonl
  evidence.jsonl
  replay.json
  hashes.json
  artifacts/...
```

## JSONL Files
Validate **each line**:
- `events.jsonl` → `events_line.schema.json`
- `evidence.jsonl` → `evidence_line.schema.json`

## Hash Conventions
- All `sha256` values are lowercase hex.
- `target.hostkey_sha256` uses OpenSSH fingerprint format: `SHA256:...`

## Strictness
- Core objects use `additionalProperties: false` to prevent silent drift.
- Event `data` is intentionally open-ended for future extensions.
