Below is a **precise, implementation-ready design** for **Capability → Execution Plan materialization** that is consistent with everything you’ve already locked in.

This is **pure transformation + binding**.  
No execution. No approval yet. No side effects.

---

## 1. Definitions (Non-Negotiable)

### Capability (Authoritative, Static)
Already exists.

A **Capability** declares:
- *What could be done*
- *Under what constraints*
- *With what risk and approval class*
- *What evidence is required*

It is **not executable**.

---

### Execution Plan (Derived, Immutable)
A **Plan** is a **materialized, concrete, auditable intent** to execute a capability *with specific parameters*.

A plan:
- Is **deterministically derived** from:
  - capability_id
  - capability_version
  - normalized user parameters
  - plan schema version
- Contains **zero executable side effects**
- Cannot be edited after creation
- Is hash-addressable

> A plan is a *promise*, not an action.

---

## 2. One-Way Pipeline (Important)

```
Capability (static, registry)
        ↓
Plan Materializer (pure function)
        ↓
Execution Plan (immutable artifact)
        ↓
Approval Gate (later)
        ↓
Executor (later)
```

There is **no reverse flow**.  
Execution cannot influence plan contents.

---

## 3. Execution Plan Schema (Authoritative)

Create a new schema file:

```
schemas/execution_plan.schema.json
```

### Core Structure

```json
{
  "schema_version": "execution-plan-v1",

  "plan_id": "blake3(...)",
  "created_at": "RFC3339",

  "capability": {
    "id": "filesystem.delete",
    "version": "1.2.0",
    "registry_hash": "blake3(capability_registry.json)"
  },

  "risk": {
    "tier": "red",
    "approval_class": "human_explicit"
  },

  "intent": {
    "description": "Delete /tmp/test.txt",
    "parameters": {
      "path": "/tmp/test.txt",
      "recursive": false
    }
  },

  "execution": {
    "engine": "argv",
    "steps": [
      {
        "argv": ["rm", "/tmp/test.txt"],
        "working_dir": "/",
        "env": {}
      }
    ]
  },

  "evidence": {
    "preconditions": [
      "path_exists:/tmp/test.txt"
    ],
    "postconditions": [
      "path_absent:/tmp/test.txt"
    ]
  },

  "approvals": {
    "required": true,
    "satisfied": false
  },

  "forensics": {
    "plan_hash": "blake3(canonical_plan_bytes)",
    "derivation_inputs": [
      "capability_id",
      "capability_version",
      "normalized_parameters"
    ]
  }
}
```

---

## 4. Determinism Rules (Hard)

The following **must** be enforced:

### Plan Hash
```
plan_hash = blake3(canonical_json(plan_without_plan_id))
plan_id   = plan_hash
```

- Canonical JSON (sorted keys, no whitespace)
- `created_at` excluded from hash

### Same Inputs → Same Plan
If any of these change, a **new plan is required**:
- capability version
- parameters
- schema version
- registry hash

---

## 5. Materializer Contract (Code-Level)

Create:

```
planner/materialize_plan.py
```

### Function Signature

```python
def materialize_plan(
    capability: Capability,
    user_parameters: dict,
    registry_hash: str,
) -> ExecutionPlan:
```

### Guarantees

The materializer **must**:

1. Validate parameters against capability schema
2. Normalize parameters (paths, booleans, ordering)
3. Resolve argv templates (no shell expansion)
4. Inject risk + approval metadata verbatim
5. Bind evidence pre/postconditions
6. Produce immutable output
7. Compute deterministic plan_id

### Forbidden
- ❌ Reading filesystem
- ❌ Executing commands
- ❌ Prompting user
- ❌ Guessing defaults not declared in capability

---

## 6. Privilege Escalation (Critical)

**Absolutely no `sudo` in argv.**

Instead:

```json
"execution": {
  "privilege": "root",
  "engine": "argv",
  "steps": [...]
}
```

Later enforcement (not here) decides:
- deny
- require TTY ritual
- require hardware key
- require signed approval

The plan merely **declares intent**.

---

## 7. Failure Modes (Must Be Loud)

Materialization **hard-fails** if:

| Condition | Result |
|---------|--------|
| Missing required param | FAIL |
| Param not in schema | FAIL |
| Capability marked disabled | FAIL |
| Risk tier unknown | FAIL |
| Evidence spec malformed | FAIL |
| Any argv element violates schema | FAIL |

No warnings.  
No auto-fix.

---

## 8. Output Storage (Recommended)

Plans should be written to:

```
plans/
  execution-plan-v1/
    <plan_id>.json
```

Append-only.  
Never overwritten.

---

## 9. What This Unlocks Next

Once this exists, the system gains:

- 🔐 Approval rituals that bind to plan_id
- 🧾 Transcript attribution (“This approval authorized *this* plan”)
- 🧠 Clear separation between *intent* and *execution*
- 🧪 Replayable, testable dry-runs
- 🚨 Zero ambiguity during red-tier actions

---

## 10. Next File to Write (Recommendation)

Start here:

```
planner/materialize_plan.py
```

Then:
1. `schemas/execution_plan.schema.json`
2. Unit tests for determinism
3. CLI: `diagnostician plan create <capability> --params ...`

When you’re ready, say **“Let’s implement the materializer”** and we’ll write it line by line.