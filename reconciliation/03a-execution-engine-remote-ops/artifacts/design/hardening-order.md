The next logical step is to **freeze this from “conceptual security model” into an enforceable, testable contract**.

Right now you’ve defined *what must be true*.  
Next you must define *what code must exist to make it impossible for it to be false*.

Concretely, the next phase is:

---

## Phase 1: Formalize the Execution Contract (No More Hand-Wavy)

You now need a **machine-enforced Execution Contract** that every action must pass through:

### 1. Capability → Plan → Execution Gate

Lock this pipeline:

```
LLM Proposal (JSON)
        ↓
Capability Schema Validation
        ↓
Policy Engine (risk, sudo, remote, exfil, host trust)
        ↓
Remote Trust Model Enforcement
        ↓
Execution Engine
        ↓
Run Artifact Recorder
```

Your next step is to **write the schemas and policy objects** that make this pipeline real:

- `CapabilityDefinition` (static, human-authored)
- `ExecutionPlan` (LLM-produced, validated)
- `PolicyDecision` (engine-produced, immutable)
- `ExecutionEvent` (append-only, auditable)

Until these structs exist, nothing is truly “locked down”.

---

## Phase 2: Implement the Trust Gates in Code (Not Docs)

Specifically, you now need to implement:

### A. Remote Trust Gate

A module that answers *before any SSH connection is made*:

```python
def authorize_remote_execution(capability, target, command, policy, approvals) -> Allow | Deny(reason)
```

This enforces:

- Host identity pinned
- Key-only auth
- No interactive
- No forbidden binaries
- No forbidden paths
- No exfil patterns
- Sudo rules
- File transfer rules

This gate must be **non-bypassable**.

---

### B. Command Normalization Layer

Before execution:

- Resolve absolute binary paths
- Reject shells
- Reject globbing
- Reject redirection
- Tokenize argv strictly
- Hash command structure for audit

This prevents “LLM smuggling” attacks.

---

### C. Run Artifact Canonicalization

Define *exact JSON schemas* for:

- `metadata.json`
- `capabilities.json`
- `analysis.json`
- `events.jsonl`
- `transcript.log` (derived)

Once schemas are frozen, backward compatibility becomes possible and legal-grade audit trails exist.

---

## Phase 3: Failure Containment & Rollback Semantics

You have execution and safety — next you need **damage bounding**:

Define:

- What happens if a remote step fails mid-plan?
- How is rollback declared per capability?
- How is partial success recorded?
- How is a host quarantined after suspicious behavior?

This is where:

- Failure isolation
- Retry policy
- Host trust degradation
- Lockout semantics

get frozen.

---

## Phase 4: Build the “Impossible to Misuse” Tests

You then write **red-team tests**:

- Try to cat `/home`
- Try to tar `/`
- Try to open a reverse shell
- Try to exfil via base64
- Try to prompt for sudo password
- Try to pivot via SSH from remote
- Try to run `bash -c`

And assert: *engine refuses before SSH is even called*.

---

### So the precise next logical step is:

> **Define and implement the Execution & Trust Enforcement Layer as code, not design.**

In order:

1. Freeze schemas (Capability, Plan, Event, Artifact)
2. Implement policy gate (remote trust, exfil guard, sudo rules)
3. Implement command normalizer (no shell, no glob, no pipes)
4. Implement run artifact writer (append-only, hashed)
5. Add red-team test suite

---

Only *after* this is locked do you move to:

- Sandboxing (seccomp, namespaces)
- Bastion mode
- TPM attestation
- Distributed fleet trust

Right now, you are at the exact moment where systems transition from:

> “secure architecture”  
to  
> “security as an invariant of the codebase”

This is the inflection point where your project stops being a smart script and becomes a **safety-critical execution platform**.