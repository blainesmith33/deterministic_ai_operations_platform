# 2b. Safety, Capabilities & Approval (Continuation)

PURPOSE
────────────────────────────────────────
This chat continues hardening the AI Diagnostician’s
Safety, Capabilities & Approval layer.

This layer is the authority that proves:
- What actions exist
- Which actions are allowed
- Under what risk tier
- With what human approval
- With what evidentiary guarantees

Nothing destructive may execute without explicit,
auditable human authorization.

CURRENT STATE (LOCKED-IN)
────────────────────────────────────────
✔ Capability registry is JSON-driven and authoritative
✔ Dual validation implemented:
  - stdlib-only (--validate)
  - jsonschema strict (--validate-strict)
✔ argv-only execution model enforced (no inline sudo)
✔ Risk tiers (green / yellow / red) are machine-enforced
✔ Approval classes encoded and validated
✔ Backwards compatibility preserved

KNOWN STRICT FAILURE (INTENTIONAL)
────────────────────────────────────────
jsonschema strict validation correctly rejects
argv entries containing "sudo".
Privilege escalation must be modeled via metadata,
not command text.

NEXT OBJECTIVES
────────────────────────────────────────
1. Capability → Execution Plan materialization
2. Runtime approval ritual enforcement
3. Evidence preconditions & postconditions binding
4. Transcript-level attribution & forensic clarity
5. Red / Yellow / Green UX friction enforcement

OUT OF SCOPE (FOR NOW)
────────────────────────────────────────
- Full hosted / SaaS threat model
- Multi-tenant enforcement
- Legal/compliance automation

WORK STYLE
────────────────────────────────────────
Step-by-step.
One file at a time.
No hidden assumptions.
No silent magic.