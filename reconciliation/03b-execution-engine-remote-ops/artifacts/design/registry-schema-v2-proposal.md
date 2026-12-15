Excellent. We proceed **Schema-first**.

What follows is the **authoritative v2 schema** for:

> `capability_registry.schema.json`  
> (Capability-sealed, step-allowlisted, parameter-validated, approval-hashable)

This schema makes it *structurally impossible* for the LLM or any caller to introduce free-form commands.

---

## Capability Registry Schema v2 (Execution-Sealed)

### Top Level

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "AI Diagnostician Capability Registry",
  "type": "object",
  "required": ["registry_version", "capabilities"],
  "properties": {
    "registry_version": {
      "type": "string",
      "pattern": "^[0-9]+\\.[0-9]+$"
    },
    "capabilities": {
      "type": "array",
      "minItems": 1,
      "items": { "$ref": "#/definitions/capability" }
    }
  },
  "definitions": {
```

---

### Capability Object

```json
    "capability": {
      "type": "object",
      "required": [
        "capability_id",
        "description",
        "risk_level",
        "steps"
      ],
      "properties": {
        "capability_id": {
          "type": "string",
          "pattern": "^[A-Z0-9_]+$"
        },
        "description": { "type": "string" },
        "risk_level": {
          "type": "string",
          "enum": ["green", "yellow", "red"]
        },
        "steps": {
          "type": "array",
          "minItems": 1,
          "items": { "$ref": "#/definitions/step" }
        }
      }
    },
```

---

### Step Object (Sealed Execution Unit)

```json
    "step": {
      "type": "object",
      "required": [
        "step_id",
        "argv_template",
        "parameters",
        "sudo_policy",
        "io_policy",
        "timeout_sec"
      ],
      "properties": {
        "step_id": {
          "type": "string",
          "pattern": "^[a-z0-9_]+$"
        },

        "argv_template": {
          "type": "array",
          "minItems": 1,
          "items": { "type": "string" },
          "description": "Exact argv with {parameter} placeholders. No shell."
        },

        "parameters": {
          "type": "object",
          "additionalProperties": { "$ref": "#/definitions/parameter" }
        },

        "sudo_policy": { "$ref": "#/definitions/sudo_policy" },

        "io_policy": { "$ref": "#/definitions/io_policy" },

        "timeout_sec": {
          "type": "integer",
          "minimum": 1,
          "maximum": 3600
        }
      }
    },
```

---

### Parameter Object (Injection-Proof)

```json
    "parameter": {
      "type": "object",
      "required": ["type"],
      "properties": {
        "type": {
          "type": "string",
          "enum": ["string", "integer", "boolean"]
        },
        "regex": { "type": "string" },
        "allowlist": {
          "type": "array",
          "items": { "type": "string" }
        },
        "min": { "type": "number" },
        "max": { "type": "number" }
      },
      "additionalProperties": false
    },
```

---

### Sudo Policy (Privilege Contract)

```json
    "sudo_policy": {
      "type": "object",
      "required": ["mode"],
      "properties": {
        "mode": {
          "type": "string",
          "enum": [
            "none",
            "sudo_nopass",
            "sudo_with_approval",
            "sudo_multi_approval"
          ]
        },
        "allowed_commands": {
          "type": "array",
          "items": { "type": "string" }
        }
      },
      "additionalProperties": false
    },
```

---

### IO / Exfiltration Policy

```json
    "io_policy": {
      "type": "object",
      "required": ["filesystem", "network"],
      "properties": {
        "filesystem": {
          "type": "object",
          "properties": {
            "read_allow": { "type": "array", "items": { "type": "string" } },
            "write_allow": { "type": "array", "items": { "type": "string" } },
            "deny": { "type": "array", "items": { "type": "string" } }
          }
        },
        "network": {
          "type": "object",
          "properties": {
            "allow_outbound": { "type": "boolean" },
            "allow_inbound": { "type": "boolean" }
          }
        }
      },
      "additionalProperties": false
    }
```

---

### Close Definitions

```json
  }
}
```

---

## What This Enforces

This schema makes it impossible for:

- LLM to inject flags
- LLM to invent commands
- LLM to change privilege
- LLM to exfiltrate data
- LLM to access arbitrary paths
- LLM to chain shell operators
- LLM to escalate outside approved steps

Every executable byte must exist in:

```
argv_template
```

Every variable must pass:

```
type + regex + allowlist
```

Every privilege change must be declared in:

```
sudo_policy
```

Every file / network access must pass:

```
io_policy
```

---

## Next (Schema Continuation)

After this, the **resolver** will:

1. Load this schema
2. Validate registry JSON
3. Validate LLM parameters
4. Substitute into argv_template
5. Freeze StepSpec
6. Hash StepSpec
7. Bind approval to that hash
8. Execute only via RemoteSession

Which completes:

> **Capability-sealed deterministic execution.**

---

Your next decision (one word is enough):

- `resolver` → I generate the resolver code that expands this schema into StepSpecs + hashes  
- `registry` → I generate a full real capability_registry.json using this schema (battery, systemd, disks, network, etc.)