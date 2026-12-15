## Evidence Model & Normalization Spec
**Add to:** AI Diagnostician – Hardware & System Diagnostics

This is the concrete contract that turns “ground truth” into stable, citeable objects that every other layer must reference.

---

# 1) Evidence Object Schema (canonical)

### 1.1 Core object (JSON)
```json
{
  "schema_version": "1.0",
  "evidence_id": "ev:hw:battery:wear:design_vs_full@host:ABCD1234",
  "kind": "battery.wear",
  "source": {
    "tool": "upower",
    "tool_version": "0.99.20",
    "adapter": "linux.upower",
    "command": "upower -d",
    "exit_code": 0
  },
  "subject": {
    "scope": "host",
    "host_fingerprint": "host:ABCD1234",
    "device_path": "/org/freedesktop/UPower/devices/battery_BAT0",
    "hardware_id": "BAT0"
  },
  "time": {
    "observed_at": "2026-01-18T20:15:22Z",
    "collected_at": "2026-01-18T20:15:24Z"
  },
  "raw": {
    "artifact_ref": "artifact://runs/20260118-201522/collect/upower.txt",
    "excerpt": { "start_line": 120, "end_line": 168 },
    "excerpt_sha256": "d7e3...9a2c",
    "full_sha256": "a14b...33f0"
  },
  "parsed": {
    "energy_full_design_wh": 58.0,
    "energy_full_wh": 41.2,
    "wear_fraction": 0.289655,
    "wear_percent": 28.9655
  },
  "quality": {
    "confidence": 0.98,
    "confidence_basis": ["tool_trusted", "fields_complete", "range_valid"],
    "severity": "info"
  },
  "tags": ["battery", "wear", "upower"],
  "links": {
    "related_evidence": ["ev:hw:battery:cycle_count@host:ABCD1234"]
  }
}
```

### 1.2 Required fields
- `schema_version`
- `evidence_id`
- `kind`
- `source.tool`, `source.adapter`, `source.command`, `source.exit_code`
- `subject.host_fingerprint`
- `time.observed_at`
- `raw.artifact_ref`, `raw.excerpt`, `raw.excerpt_sha256`
- `parsed` (may be `{}` for unparsed but must exist)
- `quality.confidence`

### 1.3 Optional (but strongly recommended)
- `source.tool_version`
- `raw.full_sha256`
- `quality.confidence_basis`, `quality.severity`
- `links.related_evidence`
- `tags`

---

# 2) Evidence Kinds (namespace + semantics)

Use stable dotted kinds so downstream rules can be deterministic:

- `battery.status`, `battery.wear`, `battery.cycle_count`, `battery.voltage_sag`
- `disk.smart.attribute`, `disk.smart.summary`, `disk.io.error_rate`
- `thermal.sensor`, `thermal.throttle_event`, `thermal.delta_ambient`
- `power.cstate`, `power.pstate`, `power.suspend_resume`
- `kernel.mce`, `kernel.oom`, `kernel.io_error`, `kernel.pcie_aer`
- `firmware.bios`, `firmware.ec`, `firmware.microcode`, `firmware.acpi`
- `fs.fsck.result`, `fs.scrub.result`, `fs.mount.errors`

**Rule:** `kind` implies *expected parsed fields* and *normalization rules*.

---

# 3) Normalization Rules

### 3.1 Units (canonical)
- Energy: `Wh`
- Power: `W`
- Voltage: `V`
- Current: `A`
- Temperature: `C`
- Time: RFC3339 timestamps + durations in `seconds`
- Capacity: `bytes` (integer)
- Rates: `bytes_per_second`, `errors_per_hour`, etc.

**Rule:** Always store both:
- `parsed.<metric>_<unit>` canonical numeric
- optionally `parsed.<metric>_raw` if the source uses weird formatting

### 3.2 Naming conventions
- `snake_case` for parsed keys
- include unit suffix in key name: `temp_c`, `power_w`, `latency_ms`
- boolean keys: `is_*` (`is_throttling`, `is_on_ac_power`)

### 3.3 OS / tool differences (adapters)
Every collector output is parsed by an *adapter* that emits canonical evidence:
- `linux.upower`, `linux.smartctl`, `linux.journalctl`, `linux.dmesg`
- `windows.wmi_battery`, `windows.smartctl`, `windows.eventlog`
- `macos.ioreg_battery`, `macos.smartctl`, etc.

**Rule:** Downstream layers never branch on OS; they branch on `kind`.

### 3.4 Value normalization
- Convert strings → numbers early
- Preserve significant digits; store raw alongside parsed if rounding might matter
- Apply sane bounds checks per `kind` (example: `temp_c` must be `[-40, 130]` unless sensor type says otherwise)
- If a field is missing, omit it (don’t set null) and drop confidence

---

# 4) Provenance Without Pasting Logs

Goal: “point from claim → evidence lines” while keeping reports clean and auditable.

### 4.1 Log artifact references
All raw outputs are stored as run artifacts (files). Evidence only stores:
- `artifact_ref` (URI-like pointer)
- line range `start_line/end_line`
- `excerpt_sha256` (hash of exactly those lines)
- optionally `full_sha256` (hash of the entire file)

### 4.2 Excerpt hashing (canonical)
Hashing algorithm:
- Normalize line endings to `\n`
- Include lines exactly as stored (no trimming)
- Hash the concatenated excerpt bytes with SHA-256

This guarantees:
- You can verify that evidence points to *specific* lines
- Reports can cite `evidence_id` + excerpt hash instead of pasting raw logs

### 4.3 “Evidence bundle” for sharing
For professional reports, optionally attach a **redacted** evidence bundle:
- the excerpt lines only (not full logs)
- keyed by `excerpt_sha256`
- so auditors can verify without exposing everything

---

# 5) Stability Requirements (Evidence IDs that don’t churn)

You want IDs stable across:
- repeated runs on same machine
- different machines (without collisions)
- OS/tool variations

### 5.1 Evidence ID format
```
ev:{domain}:{category}:{signal}:{qualifiers}@{scope}
```

Examples:
- `ev:hw:battery:wear:design_vs_full@host:ABCD1234`
- `ev:hw:disk:smart:Reallocated_Sector_Ct@disk:wwn-0x5000c500abcd1234`
- `ev:os:kernel:mce:corrected_cache_error@host:ABCD1234`

### 5.2 Scope identifiers (stable subject IDs)
- Host: `host_fingerprint` derived from stable properties (example set):
  - machine-id (Linux) / hardware UUID (Windows) / platform UUID (macOS)
  - plus vendor+model to reduce collision risk
- Disk: prefer `WWN` / `serial` (SMART), fallback to `by-id` path
- Battery: `BAT0` + DMI product + battery serial if available

**Rule:** Evidence IDs must never include run timestamps. Timestamps live in `time.*`.

### 5.3 Multiple instances per kind
When there can be many similar pieces of evidence (temps across cores, SMART attrs), the “signal” part encodes the differentiator:
- thermal sensors: `temp_cpu_pkg`, `temp_nvme_1`, `temp_gpu`
- SMART: attribute name or ID

### 5.4 When stability is impossible
If a tool can’t provide a stable device identifier:
- mark `subject.hardware_id` as best-effort
- reduce confidence
- include a `tags: ["unstable_subject"]`
- still keep `evidence_id` deterministic within a run, and “mostly stable” across runs (same enumeration order) as fallback

---

# 6) Confidence Model (simple and enforceable)

Confidence is not “LLM vibe.” It’s computed from deterministic rules:

Start at 1.0 then multiply penalties:
- tool trust: `upower` (0.98), `smartctl` (0.995), regex scrape of dmesg (0.97), etc.
- completeness penalty if key fields missing (×0.8 each missing critical field)
- range penalty if any field out-of-bounds (×0.6)
- freshness penalty if data is stale (×0.9 if older than N minutes when it matters)

Store:
- `quality.confidence`
- `quality.confidence_basis`: list of triggered rules

---

# 7) Output Guarantees (what other layers can rely on)

### Hardware & System Diagnostics guarantees:
- Evidence objects are deterministic from raw artifacts + adapter version
- Every object is:
  - citeable (`artifact_ref + line range + excerpt hash`)
  - normalized (units/names canonical)
  - stable (ID deterministic, not run-timestamped)
  - scored (confidence is computed, not guessed)

### Contract for other chats:
- **Reasoning layer** may only reference `evidence_id` + parsed fields.
- **Safety/Approval** UI must show fix justification as evidence IDs.
- **Reports** cite evidence IDs and optionally include an evidence bundle.

---

# 8) Minimal “Spec Files” to add to repo (suggested)
- `schemas/evidence.schema.json` (JSON Schema)
- `adapters/{linux,windows,macos}/...` parsers
- `normalization/units.py` + `normalization/keys.py`
- `evidence/id.py` (stable ID generation)
- `evidence/hash.py` (excerpt hashing)
- `evidence/registry.py` (kind → required fields + bounds rules)

If you want, I can also draft the **JSON Schema** itself (strict enough to validate in CI) plus a small example corpus (battery + SMART + kernel MCE) that you can use as golden tests.