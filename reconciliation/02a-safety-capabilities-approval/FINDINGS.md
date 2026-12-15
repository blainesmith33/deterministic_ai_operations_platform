# Conversation 2a — Safety, Capabilities & Approval

**First-pass recovery complete.** Sources at baseline `13fc48a12dd53ad21eee11503f1c0bde2e985bc1`: `2a. Safety, Capabilities & Approval_696d3fb0-3ff0-8333-8992-76a8f374142a.md` and matching raw JSON. 105 raw nodes, 103 active, 2 alternate (punctuation/empty). 87 nonempty visible text messages match the Markdown export. One screenshot lead is referenced in raw multimodal content; binary not recovered.

## Recovered evidence

52 artifact payloads, including the constitutional draft, original five-capability registry and schema, four successive registry source versions (original user Enum, assistant cmd replacement, later user argv snapshot, strict assistant replacement), two policy and two approval contract versions, approval-record schema, policy-fingerprint and audit-chain schema proposals, validator patches and examples, actual reported tree and terminal outputs, and 2b continuation. All are archival; not active execution source. See manifest and source locations.

## Observed history

- User reported creating SAFETY_CONSTITUTION.md and registry JSON; historical tree later lists the canonical-named registry/schema and approval policy, contract, record schema.
- File-location drift: artifacts first proposed at ai-agent root, later moved into capabilities/; the initial registry was plural-named and fixed to singular. System Python lacked pip; system package installation failed due to immutable/read-only OS. Existing ai-agent/.venv provided pip and jsonschema 4.26.0.
- User pasted the historical original Enum, later actual argv-based registry.py, and reported replacing registry.py. Exact supplied alternatives preserved separately. The original five-capability JSON uses cmd strings and an early schema requiring sudo prefix for privileged commands; later user snapshot and replacement forbid cmd and use argv. The migrated **actual** registry JSON/schema content has not yet been found in this chat.
- User-reported stdlib validation PASS; strict jsonschema validation FAIL on a firmware capability argv entry containing inline sudo (instance index 4, step index 4, argument 0). This is an observed negative-validation result, **not** a passing strict validation or proof of complete safety. The archived terminal output is retained.
- User-pasted tree reports tools/validate_capabilities.py, execution/approval.py, execution/policy_gate.py, execution/run_artifact.py, schemas/run_artifacts/*, and another separate Aletheia Forensis project. Do not merge the latter into DAIOP merely from colocated tree evidence.

## Contradictions and recovery gaps

| ID | Finding |
|---|---|
| SCA2A-01 | Original registry/schema and cmd validator required text sudo for privileged steps. Later argv design forbids cmd and inline sudo; do not silently mix versions. |
| SCA2A-02 | Strict test failed although closing assistant described the dual-layer capability foundation as “complete and working.” Preserve pass/fail distinction; strict mode has not passed in the observed 2a history. |
| SCA2A-03 | Early five-capability registry is demonstrably cmd-based, but historical failing migrated file was argv-based. Exact post-migration JSON/schema must be recovered from later chats or actual local file; do not pretend the earlier payload is the later one. |
| SCA2A-04 | Green is labelled approval_class=auto although direct owner requirement says every action requires explicit consent. Enter ritual must not be interpreted as no prompt or automatic actuation. |
| SCA2A-05 | Red dual_control is supported or proposed as future, while the root user required multiple approvers/methods. Need owner/later evidence before promoting weaker interpretation; a typed phrase alone is not sufficient evidence of multiple independent approvals. |
| SCA2A-06 | Separate approval law, policy, registry and schema versions can drift. Cross-file validator patch and fingerprint blank-hash template were proposed, not proven applied. |
| SCA2A-07 | Safety law called “machine enforced” before runtime enforcement was wired. CLI file validation does not prove all callers gate execution or prevent bypass. |
| SCA2A-08 | Early capability descriptions say green informational/reversible, elsewhere state-changing actions are escalated; formal meaning and dry-run/read-only approval scope require resolution. |
| SCA2A-09 | Approval record/audit hash chain is schema/design evidence only; no signature, hash-chain persistence, binding, or verified tamper resistance run is established. |
| SCA2A-10 | User tree shows tools/validate_capabilities.py and source/test-like artifacts without full contents. Keep as recovery leads; never delete alternate validator based on historical assistant detour. |
| SCA2A-11 | Policy fingerprints, audit hashchain schema and run manifest were proposed; tree omits the first two and the manifest. First two recovered as draft payloads; run manifest described but no full payload found in this conversation. |
| SCA2A-12 | The historical tree places Aletheia Forensis alongside the diagnostician, explicitly as a separate project. Shared path is not shared identity. |
| SCA2A-13 | Approval policy/contract variants differ in top-level structure (simple risk map vs versioned risk_tiers; rules vs binding_rules). Exact matching versions need verification. |
| SCA2A-14 | Example forensic records are illustrations (not evidence of real approvals or verified actions). Certification/legal-defensibility claims are aspirational, not measured. |

## Codex handoff

Recover the actual migrated argv registry and its schema, external validator, historical constitution, approval policy/contract/version, and the observed run-artifact schemas from local history and later chats. Compare exact hashes with preserved variants; keep historical snapshots. Validate only using safe fixtures in an isolated environment; do not execute any filesystem repair, firmware update, privilege escalation or other real remediation. Establish a regression for inline sudo rejection, unknown capability rejection, red remote denial, and approval-class compatibility; confirm all execution paths fail closed. Do not mark the layer runtime-verified until source, strict validation and end-to-end authorization tests pass.

Limited visible-content credential pattern check found no matching common key/token/private-key/credential URL or suspicious assignment signatures. This is not a full secret audit.

**Next:** 2b — Safety, Capabilities & Approval.
