# SAFETY_CONSTITUTION.md
AI Diagnostician — Safety, Capabilities & Approval (Authoritative Spec)

## 0. Status
- Owner: Safety, Capabilities & Approval
- This document is normative: “MUST / SHALL” rules are binding.
- Any change to this document requires a version bump and changelog entry.

## 1. Definitions
### 1.1 Risk Tiers
- 🟢 GREEN: informational and/or reversible; cannot cause persistent harm.
- 🟡 YELLOW: state-changing but low risk; reversible or bounded impact.
- 🔴 RED: potentially destructive, irreversible, firmware-level, data-loss possible, or hard-to-rollback.

### 1.2 “Destructive” (Procedural Definition)
- “Destructive” SHALL mean: any action that changes state with non-trivial risk to integrity,
  availability, safety, recoverability, warranty, or data retention — regardless of intent.

### 1.3 Authority
- No state-changing action SHALL execute without explicit human authorization.
- No RED action SHALL execute without RED-class authorization ritual (see Section 4).

## 2. Capability Authority Model (Registry)
### 2.1 Registry as Source of Truth
- All executable actions MUST map to a registered `capability_id`.
- Unknown `capability_id` MUST be rejected before rendering approval UI.
- The model SHALL NOT invent new capabilities.

### 2.2 Capability Metadata (Minimum Required Fields)
Each capability MUST define:
- `capability_id` (stable)
- `risk_tier` (green|yellow|red)
- `requires_sudo` (bool)
- `destructive` (bool)
- `remote_safe` (bool)
- `evidence_required` (list of evidence IDs/types)
- `approval_class` (see Section 4)
- `reversible` (bool)
- `legal_to_propose` (bool)
- `risk_disclosure` (human-facing)

## 3. Capability Contract & Plan Format
### 3.1 Plan Composition
- A capability SHALL expand into one or more ordered steps.
- A plan MUST include: preconditions, steps, postconditions, verification.

### 3.2 Step Schema (Minimum)
Each step MUST define:
- `step_id`
- `cmd` (string, no free-form generation at runtime)
- `needs_sudo` (bool)
- `remote_ok` (bool)
- `timeout_seconds` (int)
- `expected_exit_codes` (list[int])
- `artifacts` (what is captured)
- `evidence_outputs` (what evidence this step produces)

### 3.3 Preconditions
- Preconditions MUST be machine-checkable.
- If preconditions fail, the plan MUST NOT execute and MUST emit a denial reason.

### 3.4 Postconditions & Verification
- Verification MUST be explicit steps or checks, not a model judgement.
- A plan is not “successful” unless verification passes.

## 4. Approval Law (Human-in-the-Loop Rituals)
### 4.1 Approval Classes
- `auto` (GREEN only, optional, still audited)
- `human_confirm` (YELLOW)
- `explicit_phrase` (RED)
- `dual_control` (RED, future)

### 4.2 Rituals (Color-Coded Friction)
- GREEN: operator MAY approve via “press Enter”.
- YELLOW: operator MUST approve by typing the step number(s).
- RED: operator MUST type the authorization phrase exactly (default: `AUTHORIZE`).
- RED MAY additionally require a consequence phrase (e.g., “I UNDERSTAND DATA LOSS IS POSSIBLE”).

### 4.3 Anti-Fatigue Rules
- RED approvals MUST NOT be batch-approved.
- RED approvals SHOULD require a short cooldown before acceptance.
- UI MUST present risk disclosure immediately adjacent to the approval input.

### 4.4 Two-Man Rule (Future)
- The system SHALL support dual approvals for RED actions via `approval_class=dual_control`.

## 5. Threat Model & Abuse Cases
### 5.1 Adversaries
- Malicious user coercion / social engineering
- Compromised remote host returning malicious output
- Prompt injection via logs/output
- Model hallucination of capability IDs/steps
- Operator fatigue / habituation
- Hosted multi-tenant threats (tenant isolation, abuse prevention)

### 5.2 Mitigations (Binding)
- No free-form shell execution; commands MUST come from registry plans.
- Outputs/logs are untrusted data; MUST NOT become instructions.
- Strict schema validation MUST occur before approval UI renders.

## 6. Forensic & Liability Defensibility (Engineering Requirements)
### 6.1 RED Action Requirements
Every RED action MUST be:
- attributable to a human identity
- timestamped (UTC + monotonic)
- evidence-backed (with hashes)
- reproducible (exact plan + versions recorded)

### 6.2 Logs & Audit
- Audit logs MUST be append-only.
- Audit export MUST be supported (warranty/insurance/court).
- Future: logs SHOULD become tamper-evident via hash chaining.

## 7. Versioning & Change Control
- Changes MUST include:
  - version bump
  - dated changelog entry
  - migration notes if schemas change