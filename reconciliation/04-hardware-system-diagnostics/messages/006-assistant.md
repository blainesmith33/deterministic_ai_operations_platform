Got it. Here’s the **platform-universal design rule** you can drop into *Hardware & System Diagnostics* (with the exact boundary lines into *Execution Engine & Remote Ops*).

## Target Platforms: Universal, Multi-Class

### Platform classes (first-class concept)
Define a `platform_class` up front, because it constrains **what evidence exists** and **what ops are allowed**:

- `desktop` (Linux/Windows/macOS)
- `server` (Linux/Windows)
- `handheld` (SteamOS handhelds, consoles)
- `mobile` (Android/iOS) *(strictest)*

This becomes an input to:
- evidence collectors (what you can read)
- capability resolvers (what exists)
- execution policy (what you may do)

---

# 1) Capability abstraction: OS-agnostic IDs

### Rule: Capability IDs never mention OS/tooling
Examples:
- `cap:battery.status`
- `cap:disk.smart.health`
- `cap:thermal.throttle_events`
- `cap:kernel.hardware_errors`
- `cap:firmware.inventory`

**No** `cap:upower_battery` or `cap:wmi_battery`.

### OS-specific happens only in resolver layer
Each platform implements:

```json
{
  "capability_id": "cap:battery.status",
  "resolver": "linux.upower",
  "requires_admin": false,
  "collects_evidence_kinds": ["battery.status", "battery.wear"]
}
```

Windows resolver example:
```json
{
  "capability_id": "cap:battery.status",
  "resolver": "windows.wmi",
  "requires_admin": false,
  "collects_evidence_kinds": ["battery.status", "battery.cycle_count"]
}
```

Android resolver example:
```json
{
  "capability_id": "cap:battery.status",
  "resolver": "android.hal",
  "requires_admin": false,
  "collects_evidence_kinds": ["battery.status", "battery.charge_curve"]
}
```

---

# 2) Evidence normalization: multi-source, same evidence kinds

### Rule: Evidence `kind` is canonical across platforms
Same `kind`, different sources:

- Linux: ACPI / sysfs / upower / smartctl / journalctl / dmesg
- Windows: WMI / ETW / Event Log / vendor tools
- Android: HAL / logcat / dumpsys / sysfs (varies by OEM)
- iOS: sysdiagnose (limited + gated)

So your earlier spec becomes:

- `kind` is stable and universal (e.g., `battery.wear`)
- `source.adapter` identifies platform pipeline (e.g., `windows.wmi_battery`)
- `parsed` fields are canonical units/names regardless of source

### Example: same evidence kind, different provenance
Linux:
- `battery.wear` derived from `energy_full_design_wh` vs `energy_full_wh`

Windows:
- `battery.wear` derived from `DesignCapacity` vs `FullChargeCapacity` (WMI)

Android:
- `battery.wear` may be absent; instead you may only get `battery.health_state` or vendor metrics

**Rule:** Missing evidence is allowed, but must be explicit:
- evidence not produced → capability resolver reports “unsupported” or “partial”
- reasoning layer must not invent substitutes

---

# 3) Execution sandboxing: differs by platform class

You want this as a hard policy boundary:

### Desktop / Server
Allowed:
- read-only collection
- non-destructive fixes (driver reload, service restart, config changes *with approval*)
- destructive ops only behind strict gates (disk repair, firmware flash)

### Handheld / Mobile (much stricter)
Default allowed:
- read-only collection only
- *no destructive ops*
- *no firmware operations*
- very limited repair actions (maybe “clear cache” equivalents, safe resets) and often “recommendation only”

Policy expression (conceptual):
```json
{
  "platform_class": "mobile",
  "policy": {
    "allow_destructive": false,
    "allow_firmware_ops": false,
    "allow_privilege_escalation": false,
    "max_command_risk": "low"
  }
}
```

---

# 4) Where this lives (per your mapping)

### Primary home: Hardware & System Diagnostics
Because it answers:
- “What evidence exists on this platform?”
- “What can be normalized into canonical kinds?”
- “What is impossible / unavailable / untrustworthy?”

It should own:
- platform evidence matrix (Linux/Windows/Android/iOS × evidence kinds)
- adapter catalog
- normalization + canonical fields

### Touches: Execution Engine & Remote Ops
Because it implements:
- transport (SSH/WinRM/WMI/local agent/ADB/MDM/sysdiagnose import)
- privilege model (sudo/UAC/admin tokens, sandbox constraints)
- execution gating + policy enforcement by platform class

---

## Add this concrete artifact to your repo
**`platforms/platform_matrix.json`** (or YAML) with:
- `platform_os`: linux/steamos/windows/android/ios
- `platform_class`
- supported capability resolvers
- evidence kinds supported + quality notes + required privilege

This single file becomes the truth source for:
- “can we collect X here?”
- “can we ever execute Y here?”
- “what does the UI promise?”

If you want, I can draft the first version of that matrix (Linux + SteamOS + Windows) and stub Android/iOS with the realistic constraints baked in.