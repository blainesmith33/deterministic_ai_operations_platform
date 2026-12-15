This is **working correctly** now. What you just printed proves the whole “capability → plan materialization” path is coherent:

- Strict validation passes ✅
- Plan materializes ✅
- `sudo` was removed from `argv` ✅
- Privilege requirement is modeled via `needs_sudo: true` ✅
- Templating resolved `{{service_name}} → ssh.service` ✅
- Yellow tier sets `approvals.required: true` ✅
- Deterministic `plan_id` present ✅
- `registry_hash` bound in plan ✅

## One remaining inconsistency you should fix (small but important)
Your schema/constitution says “no sudo in argv”, but your **verification strings** still include literal `sudo`:

```json
"verification": [
  "sudo systemctl is-active --quiet ssh.service"
]
```

That’s not execution argv, but it’s still “command text” and it will confuse forensic clarity. Verification should be expressed either as:
- an **argv** step in a plan (preferred), or
- a **structured predicate** (better long-term), not shell text.

### Minimal fix (right now)
Change that verification string in the registry to remove `sudo` and rely on `needs_sudo` semantics, e.g.:

- `"systemctl is-active --quiet {{service_name}}"`

or better: make verification a step in the capability, like:

```json
{
  "step_id": "verify_active",
  "needs_sudo": true,
  "remote_ok": true,
  "timeout_seconds": 10,
  "expected_exit_codes": [0],
  "artifacts": ["exit_code"],
  "evidence_outputs": ["EVID_SERVICE_ACTIVE"],
  "argv": ["systemctl", "is-active", "--quiet", "{{service_name}}"]
}
```

Then remove the free-text `verification` line or keep it as a human-readable statement (“Service is active”).

---

## Hardening: add the “no sudo in argv” check in the materializer
Even though strict validation gates now protect you, defense-in-depth is cheap.

In `planner/materialize_plan.py`, after resolving argv, enforce:

```python
if any(tok == "sudo" for tok in argv_resolved):
    raise CapabilityShapeError("Forbidden: 'sudo' in argv. Use needs_sudo=true metadata.")
```

This ensures nobody can bypass the schema gate (or run with a different python) and still generate a plan containing sudo tokens.

---

## Next objective (per your list): Runtime approval ritual enforcement
You’re now ready to define the **Runtime Approval Ritual** as a separate module that:
- takes a plan
- enforces `approval_class` rules
- emits a transcript-grade approval record artifact (append-only)
- binds to `plan_id` + `registry_hash` + policy snapshot id (when you add it)

If you say “go to objective 2”, I’ll give you the next file as a full copy/paste replacement (same style), starting with the approval record schema + a CLI `approve` subcommand that creates an approval artifact but **does not execute**.