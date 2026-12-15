Target Platforms = Universal, Multi-Class

ALL Linux, SteamOS, Windows, eventually phones

This implies:

Capability abstraction must be:

OS-agnostic at the ID level

OS-specific only at the resolver layer

Evidence normalization must handle:

ACPI vs WMI vs Android HAL vs iOS sysdiagnose

Execution sandboxing must differ by platform class:

Desktop / Server

Handheld / Mobile (much stricter, probably no destructive ops at all)

Primary home:
👉 AI Diagnostician – Hardware & System Diagnostics
(what evidence exists per platform)

Also touches:
👉 Execution Engine & Remote Ops (transport + privilege model per OS)