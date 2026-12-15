Drop that whole block into **AI Diagnostician – Local LLM & Reasoning** as a first-class section (it’s the “constitution” your model runs under). Then cross-link a couple enforcement hooks into **Safety, Capabilities & Approval**.

Here’s a clean, paste-ready spec you can add.

## LLM Contract Hardening: Non-Negotiable I/O

### 1) Output must be valid JSON (and only JSON)
- **Single JSON object** as the entire response.
- **No prose**, no markdown, no code fences, no trailing commentary.
- **Allowed keys only** (strict JSON Schema, `additionalProperties: false`).
- Any schema violation ⇒ treated as a **hard failure** and retried with a “repair” prompt (or rejected if still invalid).

### 2) Allowed output fields only
Define one canonical schema for the model’s output (even if you later support “modes”).
At minimum, split into:
- `claims[]` (what the model believes is true)
- `proposals[]` (what the model wants to do)
- `refusal` (structured reason when it can’t proceed)

Absolutely forbid:
- ad-hoc fields
- nested free-text “notes”
- embedding commands outside capability steps

### 3) Mandatory evidence references per claim
Every claim must include:
- `evidence_ids: string[]` (must exist in the run’s evidence store)
- `evidence_quote_hashes?: string[]` or `source_offsets?: …` (optional but ideal)
- `explanation` must be **derived from** evidence IDs, not raw logs

Rules:
- **No evidence IDs ⇒ no claim.**
- Evidence IDs must be stable and machine-checkable.
- “General Linux knowledge” is allowed only if explicitly marked as such (see next section).

### 4) Confidence reporting rules (calibrated + bounded)
Require:
- `confidence: number` in `[0,1]`
- A discrete `confidence_level` bucket (e.g., `low|medium|high`) derived from numeric thresholds
- Optional `uncertainty_factors[]` list (e.g., “battery report missing cycle count”)

Hard constraints:
- Claims without evidence cannot exceed a low confidence ceiling (e.g., `<= 0.35`).
- Proposals with **destructive risk** require **high confidence OR explicit operator confirmation** (enforced elsewhere, but the model must still report confidence).

### 5) Refusal behavior: “insufficient evidence” is a valid outcome
Add a first-class refusal shape:
- `refusal: { reason_code, message, missing_evidence[], next_steps[] }`

Examples of refusal triggers:
- Evidence required by the schema is missing
- Ambiguous diagnosis (multiple plausible causes)
- Proposed action would be destructive without confirming evidence

This is how you prevent the model from “filling the silence” with invented certainty.

### 6) Determinism policy (when it can vary)
Default production settings:
- `temperature = 0`
- fixed seed (if supported)
- bounded `top_p`
- consistent stop sequences
- max tokens capped

Allow non-determinism **only** in clearly labeled modes:
- `mode: "explore"` (still must output valid JSON)
- Must tag any exploratory proposal as `experimental: true`
- Must not generate executable steps unless explicitly permitted by operator policy

### 7) Context budgeting rules (predictable inputs → predictable outputs)
Define a strict input layout and token budget per section, for example:
- `system_profile` summary (short, normalized)
- `evidence_index` (IDs + tiny descriptors, not raw logs)
- `top_evidence_samples` (small excerpts with hashes)
- `constraints` (capabilities available, deny-lists, risk policy summary)
- `user_goal`

Hard rules:
- Prefer **evidence index + hashes** over raw logs
- Never pass unbounded logs to the model
- Include only the **minimal** evidence needed to justify claims/proposals
- When budget is exceeded: drop lowest priority evidence first, never drop constraints/schema

### 8) Anti-“creative fixes” guardrails
Make these explicit model constraints:
- No inventing capabilities
- No proposing commands directly—only via capability steps
- No multi-hop actions without verification steps
- Every proposal must include:
  - `preconditions[]`
  - `expected_observations[]`
  - `verification[]` (post-checks)
  - `rollback[]` when applicable

---

## Cross-links (where enforcement lives)
**Reasoning chat owns:** the contract text + schema + required fields + example outputs.  
**Safety, Capabilities & Approval owns:** validation, rejection rules, risk gating, retries, and UI prompts when the model refuses or is under-evidenced.

If you want, I can also give you a compact **“golden JSON schema”** outline (with the minimal required fields) plus a **repair prompt** you can reuse whenever the model returns invalid JSON.