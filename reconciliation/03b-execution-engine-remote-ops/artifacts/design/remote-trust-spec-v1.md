Great — continuing now.

# Execution & Remote Ops Trust Model — Spec v1.0

## 0) Scope and Purpose

This spec defines the **non-bypassable enforcement layer** for:

- Local + remote execution
- Diagnostics collection (remote included)
- Human approval + step approval
- Capability resolution → deterministic command execution
- Audit trail + replay guarantees
- Exfiltration and privilege controls

This layer treats the LLM as an **untrusted planner** and treats remote targets as **potentially hostile**.

---

## 1) Definitions

### Capability
A uniquely-identified unit of authority. The **Capability ID** is the *root of executable authority*.

- A capability expands to one or more **steps**
- Each step expands to an **exact argv** command (no shell)
- Each step declares:
  - risk level (green/yellow/red)
  - sudo requirement (policy object, not boolean)
  - allowed IO (files, network, artifacts)
  - expected evidence outputs (optional)

### Step
An atomic execution unit that must be:

- **Deterministic**
- **Hashable**
- **Auditable**
- **Approval-bound**

A step is not “run some command.” A step is:

> “Run this exact argv, under this privilege context, on this pinned host identity, producing these artifacts, under this policy.”

### Evidence
A stable reference to observed data, with provenance. Evidence must be linkable to transcript lines and artifacts without needing to paste raw logs inline.

### Run
A single execution attempt producing a complete artifact directory with immutable audit records.

---

## 2) Threat Model (What you must assume)

### A) The LLM is untrusted
It may hallucinate, attempt “creative” repairs, or emit commands not grounded in evidence.

**Mitigation:** the LLM can only propose **capability IDs + parameters**. Execution is only allowed through validated capability schemas.

### B) Remote target may be hostile
Target can:
- lie about outputs
- attempt to trick the collector/executor
- try to cause the agent to exfiltrate secrets
- attempt MITM via network manipulation

**Mitigation:** pinned host identity + fail-closed + strict policy gating + minimal IO.

### C) Network is hostile
Assume MITM risk and DNS spoofing.

**Mitigation:** host key pinning (SHA256) enforced **before** any remote action, everywhere.

### D) Operator mistakes happen
Approvers might approve something they didn’t mean to.

**Mitigation:** step hashing + explicit typed approval ritual + stored approval records bound to step hash.

---

## 3) Trust Zones and Boundaries

### Trust Zones
1. **Control Plane (Local)**
   - policy engine
   - capability registry + resolver
   - approval system
   - transcript logger
   - artifact writer

2. **Remote Data Plane (Target Host)**
   - collector commands
   - executor commands
   - outputs received are untrusted *until bound as evidence*

3. **Evidence Plane**
   - normalized evidence objects
   - stable IDs referencing raw excerpts and hashes

4. **Execution Plane**
   - only validated steps
   - only through policy gate
   - only after approvals

### Boundaries (Non-bypassable)
- Any remote entry point must go through **Remote Trust Gate**
- Any command execution must go through **Step Gate**
- Any IO must go through **Exfiltration Gate**
- Any privilege escalation must go through **Sudo Policy Gate**

---

## 4) Invariants (Hard Rules)

These are absolute. If any fail, the system must **fail closed**.

### I1 — Capability IDs are the only executable authority
No freeform command strings. No “LLM says run X”.

### I2 — No shell, ever
Only argv arrays. No `bash -c`, no piping, no redirection, no `&&`.

### I3 — All remote operations require pinned host identity
Collector, executor, and any future file ops must verify:

`hostkey_sha256 == TARGET_HOSTKEY_SHA256`

**before** the connection is used.

### I4 — Step must be hash-bound and approval-bound
Every step has a **StepHash** computed from a canonical representation.

Approvals bind to StepHash (+ target identity + policy version).

### I5 — Policy gates are evaluated at execution time
No “prechecked and assumed.” Every step re-checks:
- capability allowed
- step allowed
- sudo allowed
- IO allowed
- target allowed

### I6 — Transcript is append-only and tamper-evident (within reason)
At minimum:
- ordered events
- hashes
- immutable artifact directory
- (future) optional hash chain

---

## 5) Canonical Objects

### 5.1 RemoteTrustContext
Contains immutable identity and transport constraints:

- `target_host` (dns/ip)
- `target_port`
- `target_user`
- `target_hostkey_sha256` (required for remote)
- `ssh_flags_profile` (hardened set)
- `connect_timeout`
- `policy_id` / `policy_hash`
- `target_label` (friendly name for transcript)

### 5.2 RemoteSession
A session is created only by the Trust Gate:

- `session_id` (uuid)
- `trust_context`
- `verified_hostkey_sha256`
- `opened_at`
- `transport_mode` = local|ssh|future-bastion
- `closed_at`

**Rule:** no raw SSH execution outside this session abstraction.

### 5.3 StepSpec
A step definition after resolution:

- `capability_id`
- `step_id` (stable within capability)
- `risk_level` (green/yellow/red)
- `argv` (list[str])
- `cwd` (optional, restricted)
- `env_allowlist` (optional)
- `stdin_mode` (normally none)
- `stdout_capture` (yes)
- `stderr_capture` (yes)
- `timeout_sec`
- `sudo_policy` (object)
- `io_policy` (object)
- `expected_artifacts` (optional)

### 5.4 ApprovalRecord
- `approval_id`
- `step_hash`
- `capability_id`
- `step_id`
- `risk_level`
- `approver_identity` (string)
- `approval_phrase` (typed ritual)
- `timestamp`
- `target_session_binding` (target hostkey + target label)
- `policy_hash`
- `result` = approved|denied|expired

### 5.5 ExecutionEvent (events.jsonl)
Append-only event stream:

- `ts`
- `event_type` (session_open, step_proposed, step_approved, step_started, step_finished, step_failed, policy_denied…)
- `run_id`
- `session_id`
- `step_hash` (when applicable)
- `data` (structured)

---

## 6) Hashing & Determinism

### 6.1 StepHash Canonicalization
Compute StepHash over a canonical JSON encoding of:

- `capability_id`
- `step_id`
- `risk_level`
- `argv`
- `sudo_policy` (fully expanded)
- `io_policy` (fully expanded)
- `timeout_sec`
- `target_hostkey_sha256` (or “LOCAL”)
- `policy_hash`
- `resolver_version` (so schema changes don’t collide)

**Goal:** If any executable-relevant field changes, the hash changes.

### 6.2 Deterministic Replay Mode (contract)
A replayable run must have:

- exact StepSpecs recorded
- exact approvals recorded
- exact policy hash recorded
- target identity recorded
- artifacts and transcripts recorded

Replay mode re-executes the same StepSpecs or re-validates them without re-resolving (depending on your design choice), but it must never silently drift.

---

## 7) Policy Gates

### 7.1 Policy Gate (global)
Evaluates:

- deny tools (by capability id, by step id)
- deny argv patterns (defense-in-depth)
- deny paths (glob allow/deny)
- deny network (default deny)
- deny exfil (default deny)
- deny sudo except per policy

### 7.2 Sudo Policy Object (not boolean)
Defines:

- `mode`: none | sudo -n | sudo-with-approval | sudo-with-multi-approval
- `allowed_commands`: list of argv templates or command IDs
- `require_tty`: false (must remain false)
- `timeout`: seconds (sudo timestamp behavior constraints)
- `prompt_rules`: must not allow interactive prompts; fail closed

### 7.3 Exfiltration Policy (IO Gate)
Defines:

- allowed read roots
- allowed write roots (artifacts only, ideally)
- allowed file transfer directions
- max bytes / rate limits (future)
- redaction rules (serials, usernames, IPs if needed)
- deny secrets paths (e.g., `~/.ssh`, `/etc/shadow`, browser profiles)

**Default:**
- can write only into run artifact directory (local)
- remote file transfer disabled unless capability explicitly allows it

---

## 8) Pipeline Contract (collect → analyze → approve → execute)

### 8.1 Collect
- Must open RemoteSession via Trust Gate if remote
- Can only run collector-approved capability steps
- Produces raw outputs saved as artifacts
- Produces evidence objects referencing those outputs

### 8.2 Analyze
- LLM sees evidence (or summaries) + constraints
- LLM outputs structured proposal:
  - capability IDs
  - parameters
  - must include evidence references per claim

### 8.3 Approve
- Convert proposal → resolved StepSpecs
- Compute StepHash for each step
- Present steps with:
  - risk color
  - exact argv
  - expected impact
  - evidence pointers
- Approvals generate ApprovalRecords

### 8.4 Execute
- Re-open (or reuse) RemoteSession with same pin
- For each step:
  - re-evaluate policy
  - verify approval record matches StepHash + target binding + policy hash
  - execute argv (no shell)
  - capture stdout/stderr
  - write artifacts
  - emit events.jsonl entries
  - update transcript

---

## 9) Run Artifact Directory Spec (v1)

Each run gets a folder:

`data/runs/<run_id>/`

Required files:

- `metadata.json`
  - run_id
  - start/end UTC
  - mode: dry-run|live
  - local host info
  - target label
  - target host + port + user (if remote)
  - target hostkey sha256 (if remote)
  - policy hash
  - resolver version
- `diagnostics.json` (normalized key facts + pointers to raw)
- `analysis.json` (LLM output JSON, schema-validated)
- `transcript.log` (human readable)
- `events.jsonl` (append-only structured stream)
- `evidence.jsonl` (or json) stable evidence objects
- `raw/` (raw command outputs, as files)
- `attachments/` (explicit opt-in raw logs, if enabled)

---

## 10) Step 1 Implementation Target (what we build next)

**Goal:** “Close remote identity gap in collector.”

### Required changes
1. Introduce a **single Remote Trust Gate** used by:
   - collect_diagnostics
   - execution engine
   - any future remote ops

2. Trust Gate must:
   - enforce `TARGET_HOSTKEY_SHA256` pre-connection
   - enforce hardened SSH flags
   - produce a RemoteSession object used for all remote commands

3. Collector must not call SSH directly.
   - No `subprocess.run(["ssh", ...])` in collector code.
   - Must go through `RemoteSession.run(argv)`.

4. Transcript and events must record:
   - session_open with verified hostkey
   - target label + target host
   - any denial as policy_denied with reason

---

## 11) Acceptance Criteria (Step 1)

You can consider Step 1 “done” when:

- Any attempt to run remote diagnostics without a host pin **fails closed**
- Collector and executor share the same session/trust codepath
- The verified host key fingerprint is written into `metadata.json` and transcript
- There is no remaining “raw ssh” bypass path in collector
- Unit/integration test demonstrates:
  - correct host key → works
  - wrong host key → hard fail before command execution

---

If you want, the next thing I’ll do is **Phase 2: the concrete implementation plan + code-level patch outline** for:
- the shared session factory/trust gate module
- the `collect_diagnostics.py` refactor
- the test harness for host key mismatch

And since you already have an XPS box you mentioned elsewhere, we can also align this with your real remote workflow (without changing any of the non-negotiables).