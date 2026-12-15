System Intent: AI Computer Diagnostician
Purpose

Build a local-first, safety-bounded, professionally trustworthy AI system that can:

Diagnose real computer problems (hardware, OS, power, storage, boot, performance)

Reason about them using a local LLM

Propose concrete, verifiable actions

Execute only what a human explicitly authorizes

Produce audit-quality logs suitable for professional support or repair work

This is not a chatbot.
This is an AI systems engineer in a box.

Core Philosophy

Separation of Roles

LLM = reasoning and interpretation

Capability system = authority and allowed actions

Human = final consent

Execution layer = deterministic, non-creative

Safety by Architecture, Not by Prompt

The LLM never emits shell commands.

It selects from predefined capabilities.

Each capability maps to audited, OS-specific command sets.

All commands pass a safety filter.

All execution is gated by human approval.

No Silent Autonomy

Default mode: DRY-RUN

Default decision: SKIP

Sudo is opt-in and explicitly labeled.

Nothing runs without:

Capability approval

Mode confirmation

Privilege confirmation

Local Intelligence

All reasoning runs on local models (llama.cpp, Mistral).

No cloud dependency for diagnosis.

System must work offline.

Auditability

Every run produces:

Timestamped transcript

Capability decisions

Approval decisions

Commands (or dry-run equivalents)

Outcomes and errors

Suitable for post-mortem analysis and client reporting.

Remote-First, Not Remote-Controlled

The system can diagnose and operate over SSH.

It never takes control without the operator’s consent.

The remote machine is treated as a patient, not a puppet.

What This System Is Meant to Become

A tool that can:

Look at a failing laptop and say:

“The battery is at 2.6% of design capacity; this is a hardware failure.”

Look at a corrupted filesystem and say:

“Metadata inconsistency detected; here are the safe recovery steps.”

Look at thermal throttling and say:

“Cooling path obstructed or fan failing; firmware and sensor evidence follows.”

And then:

Show exactly what it would do

Ask for permission

Execute only what was approved

Log everything

What This System Is Explicitly NOT

Not a general chatbot.

Not an auto-repair bot.

Not an unsupervised “AI sysadmin”.

Not a command-hallucinating LLM.

Not a cloud-dependent service.

Not a black box.

Long-Term Vision

This system is intended to evolve into:

A capability-bounded autonomous diagnostician

With:

RAG over vendor manuals, kernel docs, known failure modes

LoRA-tuned models specialized in:

Battery degradation analysis

SMART interpretation

Boot failure classification

Power management pathology

Still maintaining:

Human authority

Deterministic execution

Legal and ethical safety

In One Sentence

This project exists to create a trustworthy, offline, safety-certified AI systems engineer that can diagnose and repair real computers without ever taking control away from the human.