LLM Contract Hardening: “Non-negotiable I/O”

Add to: AI Diagnostician – Local LLM & Reasoning
You already have “schema output,” but also lock:

Allowed output fields only (JSON schema)

Mandatory evidence references per claim

Confidence reporting rules

Refusal behavior (“insufficient evidence”)

Determinism settings and when they’re allowed to vary (temp=0 for production, etc.)

Context budgeting rules (what gets included/omitted)

This keeps reasoning predictable and prevents “creative fixes.”