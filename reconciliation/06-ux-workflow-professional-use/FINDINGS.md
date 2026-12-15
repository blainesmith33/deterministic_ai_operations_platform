# 6. UX, Workflow & Professional Use — historical reconciliation

Reviewed all eight active visible messages and raw graph. Preserved user requirements, complete two-output report product specification, dashboard v1 specification and illustrative approval record. These are proposed designs, not an implemented dashboard, certified report system or validated legal evidence product.

**Recovered:** 8 standalone evidence payloads. See [manifest](MANIFEST.json). These are historical materials, not approved executable instructions or verified runtime components.

## Findings

1. User explicitly wants technician and client-facing reports as separate first-class outputs, with defaults and redaction rules. The historical report spec defines metadata, capability timeline, evidence registry, claims, execution and verification; customer report summarizes findings, risks, recommendations and disclosures.
2. The local dashboard is a control plane, not a chat UI: runs, evidence/reasoning/plan, approvals, live monitor, reports, suggested FastAPI backend and nine API endpoints. No actual web code or UI assets were delivered.
3. The user asks to record who approved, typed phrase, when, and capability hash. The assistant proposes storing a phrase hash rather than raw phrase and optional app signature; distinguish authentication and authorization from ritual text and a simple digest.
4. Material conflict: dashboard red workflow states a second approver is optional later, while chat 1 user explicitly requires multiple approvers/methods for red. Do not implement the weaker proposal without owner decision.
5. Approval hash proposal includes step `cmd` rather than explicit argv and omits some run/policy/target/evidence-snapshot bindings; reconcile with actual 3b plan/step schema. Any material change must invalidate the relevant approval.
6. The dashboard data layout `runs/<run_id>` adds analysis/evidence/report files but omits the earlier mandatory `plan.json`, `approvals.json`, `hashes.json`, and `transcript.log` in its example. Treat layouts as distinct proposed versions until canonical run format is reconciled.
7. Append-only logging and hash sealing alone do not establish immutability, non-repudiation or legal admissibility. Reports must accurately distinguish proposed, approved, attempted, executed, verified and failed effects.
8. Redaction requirements include serials, user names, home paths, IPs, MACs, SSH host keys and hostnames by default; client report excludes raw commands, internal IDs and prompts. Raw attachment bundles require explicit access/export controls and separate digests for redacted derivatives.
9. Backend must enforce redaction and approval policy independent of UI; local token/identity selection alone is not a complete identity model. Execute endpoint must fail closed and cannot substitute a UI click for authoritative, current and correctly bound approval.
10. Suggested `technician_transcript.schema.json` and `client_report.schema.json`, PDF generation, rendering, API and authentication were not produced in this chat. No certification, professional acceptance or runtime evidence demonstrated.

## Codex boundary

Compare historical evidence against local source and backups, preserve versions, validate with controlled tests, and separate exact recovery from new implementation. Do not treat historical assistant assertions as verified results.
