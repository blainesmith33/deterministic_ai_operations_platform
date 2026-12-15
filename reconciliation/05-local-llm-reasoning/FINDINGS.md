# 5. Local LLM & Reasoning — historical reconciliation

All five active visible messages were read and matched to raw JSON. Recovered the reasoning-layer scope, user requirements and full Non-Negotiable I/O specification. No actual model schema, grammar, repair prompt, runtime changes or model tests are provided here.

**Recovered:** 5 standalone evidence payloads. See [manifest](MANIFEST.json). These are historical materials, not approved executable instructions or verified runtime components.

## Findings

1. User requires strict structured LLM outputs, evidence references, confidence, refusal, production determinism and context budgeting. Model is advisory/constrained planner: independent safety enforcement decides execution legality.
2. The proposed single JSON object allows claims, proposals and structured refusal, rejects additional fields, and says invalid outputs trigger repair or rejection. Reconcile with existing 2a/3b proposal schema versions; no actual golden schema delivered here.
3. A valid schema prevents unauthorized output forms but cannot guarantee factual correctness, correct evidence linkage, or absence of hallucinations within an allowed field. Validate evidence existence, sufficiency and binding independently.
4. Contradiction: no evidence IDs means no claim, yet another rule permits unsupported claims at confidence <=0.35 and general Linux knowledge. Define separate non-actionable background knowledge or refusal, and prohibit unsupported actionable claims.
5. Contradiction: destructive proposals are described as requiring high confidence OR explicit confirmation, whereas user policy requires human approval for every action and stronger red approval. Confidence must never replace approval, nor confirmation replace required evidence.
6. The spec says no raw logs, but context budgeting includes small hashed excerpts. Clarify trusted normalized fields vs untrusted raw excerpts and prompt-injection handling; preserve exact inputs for replay.
7. Temperature zero and fixed seed are production requests, not deterministic output guarantees across backends, model revisions, quantization or hardware. Pin model/runtime/tokenizer/settings and verify repeated outputs independently.
8. Exploratory mode is proposed as explicitly labeled and non-executable absent operator policy; prevent exploratory artifacts from bypassing restrictions or being silently promoted.
9. Preconditions, expected observations, verification and rollback are required proposal elements but not proof that real operations are reversible. Verify capabilities and fail closed if validation/repair fails.
10. RAG, LoRA, prompt grammar, performance tuning and hallucination control remain scope items, not demonstrated implementations.

## Codex boundary

Compare historical evidence against local source and backups, preserve versions, validate with controlled tests, and separate exact recovery from new implementation. Do not treat historical assistant assertions as verified results.
