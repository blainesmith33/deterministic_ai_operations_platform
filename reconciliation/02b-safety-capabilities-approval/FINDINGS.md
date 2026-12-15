# Conversation 2b — Safety, Capabilities & Approval (continued)

**First-pass recovery complete.** 66 raw nodes, 62 active, 4 alternate; 50 nonempty active visible text messages match the Markdown export. Alternate branch contains an interrupted assistant function block and user request (preserved separately); remaining alternate metadata not a project artifact. One multimodal screenshot lead; no screenshot binary.

Recovered 43 historical artifacts with source IDs, including four materializer versions, three planner CLI versions, actual user-pasted pre-migration argv capability registry, actual registry.py, code patches, proof-bundle and mechanical migration scripts, reported validation outputs, exact two observed plan JSON objects, and continuation/alternate payloads.

## Key evidence and correction of 2a

- The actual registry was independently displayed by the user, not inferred from the earlier cmd draft. It contained seven step-leading inline sudo tokens; the proof bundle reports registry and schema hashes, byte sizes and grep locations, showing the schema/registry mismatch. Preserve this pre-migration version.
- Stdlib passed despite the mismatch. Strict mode was initially unavailable from system Python, then ran in .venv and failed as predicted. The historical migration preview lists seven changes; user then reported strict PASS. 2a's strict failure was therefore resolved in later user-reported history. The full post-migration file bytes are not pasted; Codex should locate the backup and actual file, or reproduce migration in a separate derived copy with explicit provenance and compare.
- User pasted actual registry.py, matching the 2a strict replacement text (allow surrounding newline difference), and a CLI snapshot. Initial planner directory misplaced under schemas/planner; after moving into ai-agent/planner the list command returned five registered capability IDs. blake3 missing initially, then user-reported install; strict mode uses the correct venv Python.
- User-reported strict validation passed again and two dry-run plan JSON objects were printed (green collection and yellow service restart). Materialization records registry hash, plan id/hash, risk, resolved steps, privilege metadata and evidence strings. No commands from those plans were reported executed. No independent reproducibility or schema-validation run for plan outputs claimed.

## Reconciliation findings

| ID | Finding |
|---|---|
| SCA2B-01 | User-pasted pre-migration registry with seven sudo tokens now closes the 2a recovery gap, but exact post-migration registry and full migrated schema bytes remain missing from this chat. Reported hash/byte evidence available. |
| SCA2B-02 | User-reported strict PASS after migration supersedes 2a recorded strict FAIL for later state, not retroactively. Preserve both. |
| SCA2B-03 | Green plan has approvals.required=false, directly at odds with owner root rule that EVERY action requires human approval. High-priority unresolved implementation divergence; no active authorization weakening. |
| SCA2B-04 | Yellow plan has needs_sudo=true and no inline sudo in argv, but verification remains a free-text string containing sudo. Later structured verification proposal and guard are not shown applied. Do not allow free-text verification to become implicit executable commands. |
| SCA2B-05 | Materializer variants differ: strict prohibition, temporary configurable/default permissiveness, registry-aligned version, and final proposed defense-in-depth guard. CLI strict gate is not by itself proof of non-bypassable enforcement for direct function callers. |
| SCA2B-06 | BLAKE3 mandatory behavior conflicts with proposed SHA256 fallback. Hash algorithm and canonicalization must be explicit, fixed, and bound to schema/identity; do not silently swap algorithms. No fallback adoption proven. |
| SCA2B-07 | Plan ID excludes created_at intentionally; append-only persistence needs explicit duplicate-ID behavior and collision/replay tests. Presence of one hash in each dry-run is not proof of reproducibility. |
| SCA2B-08 | The plan contains an approval requirement flag but approval runtime, record-bound gate, evidence pre/post enforcement, policy snapshot binding and red dual control are still backlog. |
| SCA2B-09 | Proof bundle has reported BLAKE3 file hashes; exact raw text vs newline/encoding differences must be matched by local Codex. Do not claim byte-for-byte local certification based on chat character counts. |
| SCA2B-10 | Historical tree shows schemas/execution_plan.schema.json and run-artifact schemas; full source for these is not present in this specific conversation. Locate in 3-series exports/local repo. |
| SCA2B-11 | Historical user explicitly requested evidence-first, exact copy/paste replacements instead of repeated guesses. Keep proof bundle as workflow evidence and avoid speculative replacement instructions. |

## Codex handoff

Locate actual final registry and backup, compare with preserved pre-migration and exact seven-change evidence. Verify matching schema bytes and recorded hashes from proof bundle. Compare four materializer and three CLI source versions to local files, preserve exact versions; regression-test strict validator gating, direct materializer rejection, deterministic plan hash with time excluded, untrusted parameters and unresolved placeholders, explicit privilege metadata, and green approval requirement. Test only materialization/mocks/fixtures; do not run real diagnostic or remediation actions. Treat two observed plan outputs as historical evidence, not fresh test runs.

Limited standard credential-signature scan found no matches in the visible text. No full credential audit performed.

**Next:** 3a — Execution Engine & Remote Ops.
