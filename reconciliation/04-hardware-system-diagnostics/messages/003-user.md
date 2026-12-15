Evidence Model & Normalization Spec

Add to: AI Diagnostician – Hardware & System Diagnostics
You already said “evidence binding,” but you’ll want a concrete spec for:

Evidence object schema (id, source, timestamp, raw excerpt hash, parsed fields, confidence)

Normalization rules (units, naming, OS differences)

Provenance (how you point from a claim → evidence lines without pasting raw logs)

Stability (evidence IDs must be stable across runs/machines)

This becomes the backbone for: reasoning, approvals, and professional reports.