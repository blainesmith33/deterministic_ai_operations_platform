Perfect drop for **AI Diagnostician – Execution Engine & Remote Ops**. Here’s a “paste-ready” section you can put straight into that chat so it becomes the canonical spec for *how actions are recorded and governed*.

---

## Run Artifact as First-Class Object (Backbone of auditability)

**Definition:** Every invocation of the agent produces a **Run Artifact**: a self-contained, replayable, auditable folder that captures *inputs → decisions → actions → outputs*.

### Goals
- **Auditability:** a technician/client can read what happened without rerunning anything.
- **Replayability:** re-run analysis, re-run execution (with approvals), or reproduce a failure.
- **Forensics:** isolate “what changed” vs “what was observed”.
- **Correctness:** transcripts and logs reflect *exactly* what ran, where, and under what privilege.

### Proposed per-run folder layout
`data/runs/<run_id>/`

- `metadata.json`
  - run_id, start/end timestamps, mode (dry-run/live), host info, agent version/git sha, target(s)
- `diagnostics.json`
  - structured collected state (system, disk, network, battery, etc.)
- `analysis.json`
  - LLM outputs (structured), confidence, references to diagnostics sections used
- `capabilities.json`
  - declared capabilities, required approvals, risk flags, policy decisions
- `transcript.log`
  - human-readable “what happened” narrative, stable ordering
- `events.jsonl`
  - append-only event stream (machine-readable): step_start, cmd_planned, approval_requested, cmd_started, cmd_result, rollback_attempted, etc.

**Design rule:** `events.jsonl` is the source of truth; `transcript.log` can be derived from it.

### Event model (events.jsonl)
Each line is a single JSON object:
- `ts` (ISO8601), `run_id`, `event_type`
- `target` (local or ssh host), `capability`, `step_id`
- `command` (exact string), `cwd`, `env_allowlist` (if any)
- `sudo` (bool), `dry_run` (bool), `timeout_s`, `attempt`
- `approval` (requested/granted/denied + actor)
- `result` (exit_code, stdout_path, stderr_path, duration_ms)
- `error` (structured exception info)

**Important:** store stdout/stderr either inline (small) or as files referenced by path to avoid huge logs.

### Replay modes
- **Replay analysis:** consume `diagnostics.json` → regenerate `analysis.json` (new model ok, but record model metadata).
- **Replay execution:** consume `analysis.json` + approvals recorded in artifact → execute planned steps (or subset) with full trace.

---

## Centralized Config & Policy Layer (Operational controls)

**Definition:** A single policy/config surface that governs **how actions run**, independent of model reasoning.

### Why it lives in Execution & Remote Ops
Because it controls:
- dry-run vs live
- sudo policy + escalation rules
- remote targets + SSH transport behavior
- timeouts/retries/backoff
- failure isolation
- logging/audit requirements
- LLM server binding details (operational wiring)

### Proposed structure
- `config.py` (or `execution/config.py`)
  - reads env + optional config file
  - produces a validated `Config` object (typed)
- `policy.py` (or `execution/policy.py`)
  - enforces “may I run this?” gates
  - emits policy decisions into `events.jsonl`

### Policy flags (examples)
- `MODE`: `DRY_RUN | LIVE`
- `SUDO_POLICY`: `NEVER | ALLOWLIST | REQUIRE_APPROVAL | ALWAYS_PROMPT`
- `REMOTE_ALLOWED`: bool
- `TARGETS`: list of ssh/local targets
- `TIMEOUT_S_DEFAULT`, `TIMEOUT_S_MAX`
- `RETRY_MAX`, `RETRY_BACKOFF`
- `LLM_ENDPOINT` / `LLAMA_CPP_PATH` (wiring)
- `LOG_LEVEL`, `REDACT_SECRETS`, `STORE_STDOUT_FILES`

### Hard rules
- **No execution without policy pass.**
- **Approvals are recorded** (who/what/when/why) in artifact.
- **Transcript correctness:** every executed command must have a corresponding `cmd_started` and `cmd_result` event.

---

## Cross-links (other chats this touches)
- **UX, Workflow & Professional Use:** run artifact is what a technician/auditor/client reads.
- **Safety, Capabilities & Approval:** approvals + safety gates must be recorded as immutable events.
- **Local LLM & Reasoning:** model selection and structured output constraints are config inputs, but execution enforces.

---

If you want, I can also give you a **minimal JSON schema** for `metadata.json`, `events.jsonl` event types, and an opinionated `run_id` format (timestamp + target + short hash) so runs sort cleanly and stay unique.