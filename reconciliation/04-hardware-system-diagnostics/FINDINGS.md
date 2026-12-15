# 4. Hardware & System Diagnostics — historical reconciliation

All seven active visible messages matched the paired raw graph. This conversation contains proposed evidence and platform contracts with illustrative JSON samples, not collected hardware measurements or delivered adapter code. The complete Evidence Model & Normalization Spec and platform design are preserved in the historical messages.

**Recovered:** 19 standalone evidence payloads. See [manifest](MANIFEST.json). These are historical materials, not approved executable instructions or verified runtime components.

## Findings

1. User requires collection of battery, SMART, thermal, power management, kernel, firmware and filesystem evidence, plus failure-pattern library and evidence binding for every proposed fix.
2. The full proposed evidence object contract defines source tool/adapter/command, stable subject, observations, raw artifact and line-range hash, parsed fields, quality, tags and links. Illustrative abbreviated hashes are not validation fixtures.
3. Stable semantic evidence IDs exclude timestamps, but the same ID can identify multiple observations. Add a separately bound observation/snapshot identity before using an ID alone for approvals or replay; reconcile with run/step binding in 3b.
4. The example command is a string whereas 2a/2b and 3b require argv-only execution. Preserve the historical example; distinguish provenance display from executable argv.
5. Unit/name normalization and canonical kinds are specified; confidence penalties are proposed deterministic heuristic weights, not calibrated measurements. Freshness depends on time; freeze evaluation context for repeatability.
6. Excerpt hashing specifies LF normalization yet refers to exact stored bytes; require an explicit canonicalization and byte/line-range definition, distinguish original file hash from normalized excerpt hash, and bind adapter/version.
7. User explicitly wants universal multi-class platform support (Linux, SteamOS, Windows, eventually phones); resolver-specific collection and execution gates should be separated from OS-agnostic capability IDs. The proposed `cap:` IDs differ from the historical registry namespace and require mapping, not silent replacement.
8. Missing/unsupported evidence must be explicit; do not substitute invented data. Mobile/handheld default restrictive handling is proposed, not proven enforcement. The desktop/server risk allowances do not supersede all-action approval and multi-red approvals from chat 1.
9. Hardware fingerprints, disk serials and report evidence bundles require privacy-aware representation; examples are illustrative. Redacted copies need their own digest and provenance, not a claim of unchanged original excerpt hash.
10. Suggested files `schemas/evidence.schema.json`, `adapters/`, `normalization/units.py`, `normalization/keys.py`, `evidence/id.py`, `evidence/hash.py`, `evidence/registry.py`, and `platforms/platform_matrix.json` are explicitly proposed but not supplied. Codex must locate genuine implementations or author separate new versions.
11. Failure-pattern mapping examples are illustrative hypotheses, not sufficient grounds for a diagnosis or automatic remediation. No real collector test, adapter, matrix or schema-validation output was delivered.

## Codex boundary

Compare historical evidence against local source and backups, preserve versions, validate with controlled tests, and separate exact recovery from new implementation. Do not treat historical assistant assertions as verified results.
