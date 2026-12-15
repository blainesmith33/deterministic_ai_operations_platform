Awesome — we’ll go **schemas-first**.

I generated the full **Run Artifact Schema Pack v1.0** (strict contracts for the whole run directory, including JSONL line schemas).

### Download the schema pack folder contents

- [run_metadata.schema.json](sandbox:/mnt/data/run_artifact_schemas/run_metadata.schema.json)
- [plan.schema.json](sandbox:/mnt/data/run_artifact_schemas/plan.schema.json)
- [approvals.schema.json](sandbox:/mnt/data/run_artifact_schemas/approvals.schema.json)
- [events_line.schema.json](sandbox:/mnt/data/run_artifact_schemas/events_line.schema.json)
- [evidence_line.schema.json](sandbox:/mnt/data/run_artifact_schemas/evidence_line.schema.json)
- [replay.schema.json](sandbox:/mnt/data/run_artifact_schemas/replay.schema.json)
- [hashes.schema.json](sandbox:/mnt/data/run_artifact_schemas/hashes.schema.json)
- [README_RUN_ARTIFACT_SCHEMAS.md](sandbox:/mnt/data/run_artifact_schemas/README_RUN_ARTIFACT_SCHEMAS.md)

### Where these plug in
These correspond exactly to the run folder contract:

```
data/runs/<run_id>/
  metadata.json
  plan.json
  approvals.json
  transcript.log
  events.jsonl   (validate each line)
  evidence.jsonl (validate each line)
  replay.json
  hashes.json
  artifacts/...
```

### Next (so this becomes real)
If you upload your existing `execution/run_artifact.py` (or whatever you’re currently using to write run outputs), I’ll give you a **single drop-in replacement** that:

- writes files to this schema
- validates them at end-of-run (fail closed)
- emits `hashes.json` with a `root_hash`

No “make these changes manually” — one replaceable file, same as we did with `fixes.py` and `resolver.py`.