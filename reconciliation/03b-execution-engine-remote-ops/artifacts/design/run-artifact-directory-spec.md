Great. Let’s proceed with **Step 3: Run-Artifact Directory Spec + Deterministic Replay Binding**.

This step makes every run:

- Forensically complete  
- Cryptographically bindable  
- Deterministically replayable  
- Auditable years later  
- Reconstructable without the LLM

No new safety philosophy here — just hard structure.

---

## 3.1 Run Directory Layout (Authoritative)

Every execution (local or remote, dry-run or live) creates exactly one immutable folder:

```
data/runs/<RUN_ID>/
```

Where `<RUN_ID>` is:

```
YYYYMMDD-HHMMSS-<target_label>-<short_hash>
```

Example:

```
20260120-103455-xps13-9f3a2c1e/
```

Inside:

```
metadata.json
policy.json
capabilities.json
analysis.json
plan.json
approvals.json
transcript.log
events.jsonl
evidence.jsonl
artifacts/
  stdout/
  stderr/
  files/
replay.json
hashes.json
```

---

## 3.2 File Roles (Exact Semantics)

### metadata.json
Immutable identity:

```json
{
  "run_id": "...",
  "timestamp_utc": "...",
  "target": {
    "label": "xps-13-9360",
    "hostkey_sha256": "...",
    "os": "linux",
    "arch": "x86_64",
    "remote": true
  },
  "engine_version": "...",
  "resolver_version": "...",
  "policy_hash": "...",
  "registry_hash": "..."
}
```

### policy.json
The exact policy snapshot used (deny lists, exfil rules, sudo rules).

### capabilities.json
Resolved capability graph for this run (after OS mapping, before execution).

### analysis.json
LLM output (structured, evidence-bound, no commands).

### plan.json
Resolved StepSpecs (argv, needs_sudo, timeouts, IO policy, hashes).

### approvals.json
Every approval record:

```json
{
  "step_hash": "...",
  "risk": "red",
  "approvers": ["kimberly"],
  "method": "typed_phrase",
  "timestamp": "...",
  "capability_id": "...",
  "target_binding": "..."
}
```

### transcript.log
Human-readable linear log (what you already have, but now bound to run_id).

### events.jsonl
Machine-readable event stream:

```
SESSION_OPEN
STEP_APPROVED
STEP_EXEC_START
STDOUT_CHUNK
STDERR_CHUNK
STEP_EXIT
POLICY_BLOCK
RUN_ABORT
```

### evidence.jsonl
Evidence objects (what your reasoning already references):

```json
{
  "evidence_id": "EVID_UPTIME",
  "source": "stdout",
  "step_id": "collect_uptime",
  "hash": "...",
  "excerpt": "..."
}
```

### artifacts/
Raw captured outputs, named by step hash.

### replay.json
Everything needed to deterministically re-execute:

```json
{
  "target": "...",
  "hostkey": "...",
  "steps": [
    {
      "step_hash": "...",
      "argv": ["uname","-a"],
      "needs_sudo": false,
      "timeout": 10,
      "expected_exit_codes": [0]
    }
  ],
  "approval_chain_hash": "...",
  "policy_hash": "...",
  "registry_hash": "..."
}
```

### hashes.json
Merkle-style root:

```json
{
  "metadata_hash": "...",
  "policy_hash": "...",
  "registry_hash": "...",
  "plan_hash": "...",
  "approval_chain_hash": "...",
  "transcript_hash": "...",
  "events_hash": "...",
  "evidence_hash": "...",
  "root_hash": "..."
}
```

This `root_hash` is what you can later sign, notarize, or TPM-seal.

---

## 3.3 Deterministic Replay Contract

Replay mode means:

```
ai-agent replay data/runs/20260120-103455-xps13-9f3a2c1e/
```

Rules:

1. No LLM involved.
2. No planning.
3. No re-approval.
4. Only:
   - Verify host identity
   - Verify policy hash
   - Verify registry hash
   - Verify approval chain hash
   - Re-execute StepSpecs in order
5. Byte-for-byte argv match required.
6. Any drift → abort.

This is what makes your system:

> A cryptographically replayable operations engine, not a chatbot.

---

## 3.4 Binding to Your Existing Code

Where this plugs in:

| Component | Change |
|------------|--------|
| execution/transcript.py | Write into run folder instead of flat file |
| approval.py | Emit approvals.json |
| policy_gate.py | Emit policy.json + decision events |
| fixes.py | Stream stdout/stderr into artifacts/ + events.jsonl |
| resolver.py | Emit plan.json + capabilities.json |
| analysis | Emit analysis.json (already structured) |
| new | run_artifact.py becomes the single writer of run state |

You already have most of this logic scattered. Step 3 is just **formalizing and freezing the layout**.

---

## 3.5 Security Properties You Gain

After Step 3:

- Every run is:
  - Tamper-evident
  - Replayable
  - Auditable
  - Chain-of-custody bound
- Approval cannot be separated from:
  - Target identity
  - Policy
  - Capability
  - Exact argv
- You can later add:
  - TPM sealing
  - Hardware attestation
  - Legal audit exports
  - Signed forensic bundles

---

Next after this (Step 4 in your list):

**Rollback Contract & Failure Isolation**
– per-step undo specs  
– state snapshot points  
– safe partial failure recovery  
– red-capability quarantine hooks  

But Step 3 is the foundation that makes rollback provable and replay meaningful.

When you’re ready, I can:

- Produce a **drop-in `run_artifact.py` implementation** that creates this structure, or  
- First generate the **exact JSON schemas** for each of these files so your validator can enforce them.