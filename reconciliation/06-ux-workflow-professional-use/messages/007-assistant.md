Yep — this is the UX “endgame”: a **local control plane** for evidence → reasoning → proposed actions → approvals → execution → audit trail.

Below is a concrete **Custom Web Dashboard v1 spec** that fits your vision and cleanly splits ownership between **UX** and **Execution/Remote Ops**.

## Product: Local Web Dashboard (AI Systems Engineer in a Box)

### Core goals
- Make the system feel like an **engineering console**, not a chat.
- Force an **approval ritual** with strong auditability.
- Present **evidence-first**, reasoning second, commands last.
- Produce a **repair-report grade** transcript + client report from the same run.

---

## UX Surface (belongs here)

### Primary screens
1. **Runs**
   - List of runs with status: `collecting | analyzing | awaiting_approval | executing | completed | failed`
   - Filters: host, risk level, date, “awaiting approval”
   - Click → opens Run Detail

2. **Run Detail (the main console)**
   - Left: **Evidence panel**
     - Evidence IDs, sources, timestamps, normalized fields
     - Expand to see excerpt (redacted by policy) + hash
   - Center: **Reasoning panel**
     - Claims → evidence_id links
     - Confidence + alternative hypotheses
     - “What changed since last run?” diff view (optional v1.1)
   - Right: **Capabilities / Proposed Plan**
     - Capability cards with **risk color** (green/yellow/red)
     - Each card shows:
       - capability_id
       - capability_hash (content-addressed)
       - steps count
       - needs_sudo / remote flags
       - preconditions & postconditions (expand)
       - “view exact commands” (gated by “technician mode”)

3. **Approval Ritual Modal**
   - Opens when clicking “Approve & Execute” (or per-capability)
   - Shows:
     - Capability summary + risk disclosure text
     - Diff vs dry-run plan (if any)
     - What will be executed (step list, no hidden steps)
   - Requires:
     - Operator name / role (or selected identity)
     - Typed phrase (configurable, e.g. `APPROVE CAPABILITY <hash>` or a full sentence)
     - Optional “reason code” dropdown (Repair / Test / Emergency / Customer request)
     - Optional ticket/RMA number
   - Produces: a signed approval record bound to capability hash

4. **Execution Monitor**
   - Real-time step timeline:
     - step start/end times, exit codes, stdout/stderr hashes
     - postcondition checks
     - “stop after this step” (if you support pause points)
   - “Generate Technician Transcript” / “Generate Client Report”

5. **Reports**
   - Rendered HTML preview + export PDF
   - Shows redaction status + attachment bundle option
   - “Evidence bundle zip” download (technician mode)

### Risk colors (UI rules)
- Green: non-destructive, no sudo, local read-only, safe proofs
- Yellow: sudo OR changes reversible OR mild data risk
- Red: destructive/irreversible actions, disk operations, firmware, deletes, remote sudo

Make the UI treat **red** as a *workflow*, not a color:
- extra disclosure text
- require “reason”
- require re-type full phrase
- optional second approver later (v2)

---

## Approval + Audit Binding (shared with Execution Engine)

This is the critical bit you called out: **approval is cryptographically tied to exactly what will run**.

### Capability hash (content-addressed)
Define a canonical JSON serialization for the capability proposal:
- capability_id
- version
- steps (cmd, needs_sudo, timeout, remote_ok, expected_exit_codes)
- preconditions
- postconditions
- risk_level
- evidence_ids referenced

Then:
- `capability_hash = SHA256(canonical_json_bytes)`

### Approval record (immutable)
Store an append-only record, e.g. `events.jsonl`:

```json
{
  "event_type": "capability_approved",
  "run_id": "2026-01-18T...Z-hostX",
  "capability_id": "FSCK_REPAIR",
  "capability_hash": "sha256:...",
  "operator": { "name": "Blaine", "role": "owner" },
  "typed_phrase_hash": "sha256:...", 
  "typed_phrase_policy_id": "approval_phrase_v1",
  "reason": "repair",
  "timestamp": "2026-01-18T21:05:12Z",
  "ui_session_id": "...",
  "client_ip_redacted": true
}
```

Notes:
- Store **hash of typed phrase**, not raw phrase (keeps ritual + privacy).
- If you want stronger: include a local signing key for the app and sign the record.

### Execution gate
Execution engine must refuse to run unless:
- approval exists for `(run_id, capability_hash)`
- approval timestamp is within policy window (optional)
- capability proposal in memory matches exactly the approved hash

---

## Local Architecture (minimal but correct)

### Processes (typical layout)
- **Dashboard backend** (FastAPI recommended)
  - Serves API + static frontend
  - Owns auth (even if just local token)
  - Owns approvals, redaction, report rendering
- **Execution engine** (your existing runner)
  - Provides run state + executes steps
  - Writes artifacts (run folder)
- **llama.cpp server**
  - Local inference endpoint

### Data backbone: Run Artifact folder
This matches your earlier “run artifact as first-class object”:
- `runs/<run_id>/`
  - `metadata.json`
  - `diagnostics.json`
  - `evidence.json`
  - `analysis.json`
  - `capabilities.json` (the proposed plan)
  - `events.jsonl` (approvals + execution events)
  - `transcript_tech.md|pdf`
  - `report_client.md|pdf`
  - `attachments/` (optional raw logs)

Dashboard should primarily **read/write into the run folder**, so everything is portable and auditable.

---

## API surface (backend ↔ frontend)

Minimum endpoints:
- `GET /api/runs`
- `GET /api/runs/{run_id}`
- `GET /api/runs/{run_id}/evidence`
- `GET /api/runs/{run_id}/analysis`
- `GET /api/runs/{run_id}/capabilities`
- `POST /api/runs/{run_id}/approve`  (writes approval event)
- `POST /api/runs/{run_id}/execute`  (kicks execution; engine enforces gate)
- `GET /api/runs/{run_id}/events/stream` (SSE/WebSocket for live timeline)
- `POST /api/runs/{run_id}/reports/generate` (tech + client)
- `GET /api/runs/{run_id}/reports/{type}`

---

## Redaction rules (owned by UX, enforced in backend)
Two display modes:
- **Client mode:** always redacted, no commands, no IDs like serial/IP/usernames
- **Technician mode:** shows evidence IDs + optional raw excerpts (still redacted by default; “reveal sensitive” requires extra click + local password/token)

Backend should implement a **redaction transform** so the frontend never receives sensitive values unless explicitly allowed.

---

## What goes in which chat

### 👉 UX, Workflow & Professional Use (this chat)
- IA / screen flows / interaction model
- Risk color semantics + rituals
- Report templates and PDF rendering rules
- Redaction policy and “technician vs client mode”
- Operator identity UX and sign-off UX

### 👉 Execution Engine & Remote Ops
- Approval gating enforcement
- Capability hash canonicalization
- Event log append-only model
- Streaming execution events
- Remote trust model + restrictions (no interactive shells, path allowlists, etc.)

---

## What I’d lock in as “v1 non-negotiables”
- Capability hash + approval binding (no hash, no execute)
- Append-only `events.jsonl`
- Two views (technician/client) with strict redaction
- Live execution timeline with postcondition checks
- Report generation from the run artifact, not from the UI state

If you want, next we can write the **exact v1 UI wire outline + run-page layout** (component tree + what data each panel consumes) so you can build it fast without the design drifting back into “chat app with logs.”