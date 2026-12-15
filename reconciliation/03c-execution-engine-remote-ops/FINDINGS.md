# 3c. Execution Engine & Remote Ops — historical reconciliation

Reviewed all 18 active visible messages and four alternate visible messages against the paired raw graph. Recovered the substantive handoffs, terminal outputs and proposed commands; no new application source implementation exists in this conversation. Historical privileged commands are evidence only, not a current runbook.

**Recovered:** 35 standalone evidence payloads. See [manifest](MANIFEST.json). These are historical materials, not approved executable instructions or verified runtime components.

## Findings

1. The user handoff records the collect → analyze → approve → plan → execute → audit → hash-seal pipeline, six run artifacts, argv-only execution, step approvals, and remote pin design. This is a historical assertion, not a verified end-to-end test.
2. The prior reimage and project-directory move precede llama-server early exit and refused loopback connections; executable bit, ABI incompatibility, model path and cache OOM are hypotheses, not confirmed causes.
3. The first rebuild failed because cmake was absent. The next package-install attempt failed on a read-only root filesystem.
4. Keyring write and package signature trust failures followed. The historical assistant proposed deleting/recreating keyrings and locally signing keys, including a key ID not corroborated by the user logs. Do not replay these trust changes without independently validating OS vendor provenance and policy.
5. User package-install transcript reports 21/21 package installations and post-transaction hooks including cmake and ninja. That is evidence of installation, not of a working compiler toolchain or restored root lock.
6. The subsequent actual build failed around 5% with missing C library and system headers, including stdint.h, stdio.h, features.h and arpa/inet.h; no successful binary version output appears.
7. The final assistant proposes installing glibc and linux-api-headers and rebuilding. No resulting installation or successful rebuild is documented.
8. The historical rebuild path alternates between a repo-relative vendor directory and a home-directory absolute path; the reported compiler path includes ai-agent. Codex must inventory actual paths and build/runtime dependencies before choosing a command.
9. The proposed memory flag --cache-ram 0 and model path are unverified for the actual llama.cpp revision and local model inventory.
10. There is no clean OS-rebuild closure, successful llama-server health check, fresh sealed run artifact bundle, or verified remote transport here. Earlier architecture-complete/replay-ready claims are not equivalent to tested integration.

## Codex boundary

Compare historical evidence against local source and backups, preserve versions, validate with controlled tests, and separate exact recovery from new implementation. Do not treat historical assistant assertions as verified results.
