# Deterministic AI Operations Platform

**Deterministic AI Operations Platform (DAIOP)** is a governed platform for turning probabilistic AI analysis into policy-controlled, human-authorized, deterministic operations.

It is designed to let AI observe systems, interpret evidence, and propose actions without allowing the model itself to become the execution authority. Diagnostics and remediation are its first implemented use case, but the platform is intended to govern a much broader range of consequential technical operations.

> **AI proposes. Humans authorize. Governance executes.**

> **Canonical repository status (2026-12-15):** Historical first-pass recovery of the 12 supplied Ai Diagnostician conversation pairs is complete: 570 archival payloads with source manifests and findings. All 24 original export blob IDs are unchanged. [Recovery register](reconciliation/README.md) · [Codex engineering handoff](reconciliation/CODEX_HANDOFF.md) · [Project status](PROJECT_STATUS.md). Recovered artifacts are evidence, not the active runtime. The separate broader DAIOP project corpus remains to be incorporated; no current integrated execution or test result is certified.

## Project status

DAIOP is an active research and development project.

The project is beyond the conceptual stage: it has an early working diagnostic vertical slice, a formal governance architecture, an established capability-registry foundation, policy and approval contracts, and partial execution and audit infrastructure. The complete end-to-end platform is still under development.

DAIOP is **not yet production-ready**. Deterministic execution, fully bound run artifacts, replay verification, cross-platform validation, infrastructure drift detection, and remote execution controls remain incomplete or planned.

## Why DAIOP exists

AI models are useful for interpreting complicated evidence, recognizing patterns, explaining likely causes, and proposing possible solutions. They are not inherently reliable execution authorities.

An ordinary AI-assisted operations workflow may allow a model to:

- generate plausible but incorrect commands;
- recommend actions that are not traceable to evidence;
- operate against an environment it does not fully understand;
- alter system state without a meaningful authorization boundary;
- produce results that cannot be reproduced later;
- or leave no authoritative record of what was proposed, approved, and executed.

DAIOP addresses this problem by placing deterministic operational controls around probabilistic AI reasoning.

The model may analyze and recommend. It may not independently invent and execute arbitrary operations. Every consequential action must be represented by a registered capability, evaluated by policy, explicitly authorized by a human under the owner's original all-action approval requirement, executed through a controlled boundary, and recorded as part of an auditable run.

## Core principles

- **Human authority remains final.** AI analysis never substitutes for authorization.
- **Evidence precedes remediation.** Recommendations must be tied to collected and preserved evidence.
- **Capabilities replace arbitrary commands.** Models request known operations rather than emitting unrestricted shell instructions.
- **Policy is evaluated before execution.** A valid capability is not automatically a permitted action.
- **Execution is structured and bounded.** Approved operations are resolved into deterministic argument vectors and controlled execution contracts.
- **Approval is plan-specific.** A materially changed plan requires renewed authorization.
- **Every consequential run is auditable.** Evidence, decisions, versions, approvals, actions, and outcomes must remain connected.
- **Failure is explicit.** Refusal or a controlled stop is preferable to unsupported action.
- **Reproducibility is a system property.** Models, policies, capabilities, configurations, evidence, and results must be versioned and bound together.

## Governed operational lifecycle

```mermaid
flowchart TD
    A[Collect evidence] --> B[AI analysis]
    B --> C[Structured action plan]
    C --> D[Capability resolution]
    D --> E[Policy evaluation]
    E --> F[Human authorization]
    F --> G[Deterministic execution]
    G --> H[Audit artifact]
    H --> I[Replay and verification]
```

At every transition, the platform must either produce a valid governed result or stop explicitly. No component may silently bypass the registry, policy, approval, or execution boundaries.

## What the platform does

### Collects and preserves operational evidence

DAIOP collects technical evidence from local or remote target environments and preserves its provenance. Evidence is treated as part of the run record, not as disposable model context. Diagnostic evidence is the first implemented evidence class, not the platform's final boundary.

### Uses AI for analysis and planning

AI models interpret the collected evidence, identify likely conditions, explain their reasoning, and prepare structured recommendations. The model remains an analytical component rather than an execution authority.

### Resolves actions through a capability registry

The capability registry defines which operational actions exist. Each capability can specify:

- a stable identity and version;
- supported platforms;
- accepted parameters;
- validation and normalization rules;
- execution restrictions;
- and platform-specific bindings.

The model requests a capability with structured parameters. The platform determines whether that capability exists and how it maps to the target environment.

### Applies policy and approval gates

Before execution, the proposed plan is evaluated against applicable policy. The original owner requirements specify human approval for every action and multiple approval methods/approvers for red-risk actions. Later draft artifacts conflict with those requirements; the recovery does not adopt the weaker drafts. Authorization must attach to the exact governed plan and remain valid at execution.

### Executes deterministic operations

The executor receives only the operation resolved and approved by the preceding layers. It does not execute arbitrary model-generated shell strings. Dry-run behavior, privilege controls, validation, and controlled failure handling provide additional containment.

### Produces audit-bound artifacts

The intended run artifact binds together:

- diagnostic evidence and provenance;
- AI analysis and the structured plan;
- model and configuration identity;
- capability and policy versions;
- resolution and policy decisions;
- human authorization;
- executed operations;
- step-by-step results;
- failures, refusals, and partial completion states;
- and integrity hashes.

### Enables replay and verification

Replay is intended to verify whether a governed run can be reconstructed and whether changes to models, capabilities, policies, bindings, or environments have altered its behavior.

## What “deterministic” means

DAIOP does not claim that the language model itself is deterministic.

Determinism is established around the model by controlling and recording:

- the evidence supplied to analysis;
- the model, prompt, and inference configuration;
- the capability definitions available to the planner;
- normalization and platform-resolution rules;
- policy state;
- the exact plan presented for approval;
- the authorization decision;
- the structured operation passed to execution;
- and the resulting artifacts and hashes.

The model may reason probabilistically. The operational system surrounding it must remain bounded, inspectable, and reproducible.

## Architecture

The broader DAIOP architecture identifies eleven governed subsystems. The maturity labels below describe historical design and reported prototype progress, not verified capabilities of this checkout:

| Subsystem | Responsibility | Current maturity |
|---|---|---|
| **S0 — Project Index & Governance** | Project identity, architectural authority, change control, integrity records, and subsystem coordination | Established |
| **S1 — Capability Registry & Resolution Engine** | Versioned capability contracts, validation, normalization, migration, and platform binding | Formal foundation completed |
| **S2 — Policy Gate & Human Approval Enforcement** | Policy evaluation and explicit authorization boundaries | Formally defined; runtime hardening continues |
| **S3 — Deterministic Execution** | Execution of only the exact structured operation that was resolved and authorized | Partially implemented |
| **S4 — Run Artifact & Audit Binding** | Schema-bound, hash-linked records of the governed run lifecycle | Partially implemented |
| **S5 — Replay & Reproducibility** | Reconstruction and verification of prior governed runs | Designed; implementation incomplete |
| **S6 — Model Registry** | Model identity, versioning, configuration, integrity, and deployment roles | Scaffolded |
| **S7 — Diagnostic Evidence** | Evidence collection, normalization, provenance, and lifecycle governance | Collection exists; formal subsystem incomplete |
| **S8 — Validation & Benchmarking** | Reproducible benchmarks, result evaluation, and regression detection | Requirements defined |
| **S9 — Infrastructure Drift Detection** | Detection of changes in environments, bindings, policies, and capabilities | Planned |
| **S10 — Remote Execution Control Envelope** | Extension of governed execution to remote infrastructure | Planned |

## Current progress

### Completed or substantially established

- Project mission, governing principles, and system boundaries
- Canonical S0–S10 architecture and subsystem ordering
- Governance, change-control, activity-log, and integrity-record practices
- Early local diagnostic and AI-analysis vertical slice
- Local inference support and model-registry groundwork
- Capability-based recommendation and execution approach
- Formal S1 capability-registry and resolution contracts
- Capability validation, migration, and enforcement artifacts
- Formal S2 policy and human-approval boundary
- Partial planning, execution-gate, logging, and run-history infrastructure
- Dry-run and elevated-privilege safety controls in the prototype lineage

### In progress or incomplete

- Determinism Envelope Specification
- Non-bypassable end-to-end policy enforcement
- Hardened deterministic multi-step execution
- Complete schema-governed run artifacts
- Cryptographic binding of evidence, model, policy, capability, approval, execution, and results
- Replay and reproducibility verification
- Complete model-registry hash binding
- Evidence normalization and provenance enforcement
- Benchmark schemas, metrics, and regression testing
- Cross-platform and multi-hardware validation
- Threat modeling and failure-containment validation

### Planned expansion

- Infrastructure drift detection
- Governed remote execution
- Broader Linux, Windows, SteamOS, macOS, mobile, and embedded validation
- Larger-scale laboratory and hardware testing
- Long-term institutional and research deployment

## Prototype lineage

The project originated in a local AI-assisted diagnostics workflow that demonstrated the basic vertical path:

1. collect system diagnostics;
2. preserve evidence;
3. analyze that evidence with a local model;
4. produce capability-based recommendations;
5. gate consequential operations;
6. execute in dry-run or explicitly authorized modes;
7. preserve logs and transcripts.

That prototype demonstrated portions of the central concept, but DAIOP has evolved beyond a single diagnostic or computer-repair application. The platform is intended to provide reusable governed operations infrastructure for technical systems in which AI recommendations may lead to consequential changes.

The original Ai Diagnostician project is the diagnostic reference application and implementation lineage; DAIOP is the reusable platform. The historical analysis records the owner's intent to migrate both together. Intermediate DAIDP, DAIRP and GAOI names are retained in archival evidence rather than treated as separate active products.

## Intended use cases

DAIOP is being designed for areas such as:

- workstation and server diagnostics;
- controlled remediation planning;
- infrastructure maintenance;
- configuration and compliance operations;
- reproducible technical investigations;
- cross-platform validation;
- regression and drift detection;
- governed local and remote automation;
- and research into accountable human–AI operations.

The same architecture may eventually support other consequential domains, but expansion must preserve the platform’s evidence, policy, authorization, execution, and audit guarantees.

## Security boundary

DAIOP treats model output as untrusted input.

The intended execution boundary prohibits:

- arbitrary AI-generated shell execution;
- direct registry bypass;
- policy bypass;
- implicit or reusable blanket approval;
- silent privilege escalation;
- and unsupported action when required evidence or validation is missing.

Until the remaining enforcement, threat-modeling, replay, and cross-platform work is complete, this repository should be treated as experimental research software. Do not use it as an unsupervised execution authority or deploy it against critical infrastructure.

## Development priorities

The immediate engineering priorities are:

1. finalize the Determinism Envelope Specification;
2. complete and harden deterministic execution;
3. make the policy and approval boundary demonstrably non-bypassable;
4. finalize schema-bound run artifacts;
5. bind all governed inputs, decisions, versions, and results into a verifiable run package;
6. implement replay and reproducibility validation;
7. formalize diagnostic evidence provenance;
8. build benchmarking and regression infrastructure;
9. validate behavior across hardware and operating-system boundaries;
10. develop drift detection and governed remote execution.

## Contributing

DAIOP is currently under active architectural and implementation development. Contribution guidance, development-environment instructions, testing requirements, and governance procedures will be added as the repository is prepared for external collaboration.

Changes affecting capability contracts, policy semantics, approval rules, execution behavior, artifact schemas, or determinism guarantees should be treated as governance changes—not ordinary implementation details.

## License

No license has been declared in this README. Until a license is added to the repository, no permission to use, modify, or distribute the project should be assumed.

---

**Deterministic AI Operations Platform** exists to make AI operationally useful without surrendering human authority, evidentiary traceability, or control over consequential action.
