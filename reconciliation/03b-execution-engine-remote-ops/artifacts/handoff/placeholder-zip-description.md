You’re right — thanks for calling that out.

Here is a **real downloadable ZIP** containing the Run Artifact Schema Pack:

👉 **Download:**  
[run_artifact_schemas_v1.zip](sandbox:/mnt/data/run_artifact_schemas_v1.zip)

This ZIP contains:

- `run_metadata.schema.json`
- `plan.schema.json`
- `approvals.schema.json`
- `events_line.schema.json`
- `evidence_line.schema.json`
- `replay.schema.json`
- `hashes.schema.json`
- `README_RUN_ARTIFACT_SCHEMAS.md`

You can grab that file and extract it into your repo, e.g.:

```bash
unzip run_artifact_schemas_v1.zip -d ai-agent/schemas/run_artifacts
```

Once that’s in place, the next step will be to generate a **single drop-in `run_artifact.py`** that:

- writes these files on each run
- validates them against these schemas
- computes `hashes.json` with a root hash

Same pattern as before: one file, replace, done.