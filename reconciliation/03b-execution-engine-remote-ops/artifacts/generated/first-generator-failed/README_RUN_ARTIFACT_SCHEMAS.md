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
- `events.jsonl`: validate each line against `events_line.schema.json`
- `evidence.jsonl`: validate each line against `evidence_line.schema.json`

## Hash Conventions
- All hashes are lowercase hex `sha256` unless otherwise stated.
- `target.hostkey_sha256` uses OpenSSH format `SHA256:...` (base64).

## Strictness
- `additionalProperties: false` is used for the core objects to prevent drift.
- `data` inside events is intentionally open-ended to allow structured extensions without breaking the contract.
