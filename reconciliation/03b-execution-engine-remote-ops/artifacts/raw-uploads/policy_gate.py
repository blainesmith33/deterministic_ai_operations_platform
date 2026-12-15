# execution/policy_gate.py
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Optional, Tuple

from .schemas import (
    ApprovalRecord,
    CapabilityDefinition,
    ExecutionPlan,
    PolicyDecision,
    RiskLevel,
    RunMode,
    StepSpec,
    TargetType,
)

# -------------------------
# Config (operational policy)
# -------------------------

class SudoPolicy(str, Enum):
    NEVER = "NEVER"
    REQUIRE_APPROVAL = "REQUIRE_APPROVAL"
    ALLOWLIST = "ALLOWLIST"


@dataclass(frozen=True)
class ExecutionPolicyConfig:
    # Remote posture
    remote_allowed: bool = True
    require_pinned_hostkey_for_remote: bool = True
    allow_file_transfer: bool = False  # default DENY

    # Sudo posture
    sudo_policy: SudoPolicy = SudoPolicy.REQUIRE_APPROVAL

    # High-level run controls
    allow_destructive: bool = False  # default DENY unless explicitly enabled
    allow_live_mode: bool = True     # you can set False to force DRY_RUN in some builds

    # Exfil guardrails
    enable_exfil_guard: bool = True


# -------------------------
# Exceptions
# -------------------------

class PolicyGateError(Exception):
    pass


# -------------------------
# Exfil guardrails (v1)
# -------------------------

# Binaries commonly used for bulk copy / packaging / exfil
BANNED_BULK_TOOLS = {
    "tar", "gtar", "zip", "unzip", "7z",
    "rsync", "scp", "sftp",
    "dd", "dcfldd",
    "base64", "openssl",  # often used to encode/stream data out
    "nc", "netcat", "ncat", "socat",
    "curl", "wget", "ftp",
}

# Sensitive path prefixes (deny by default)
BANNED_PATH_PREFIXES = (
    "/home/",
    "/root/",
    "/etc/shadow",
    "/etc/gshadow",
    "/etc/ssh/",
)

# Also block explicit ssh key dirs even if path is weirdly referenced
BANNED_PATH_SUBSTRINGS = (
    ".ssh/",
    "id_rsa",
    "id_ed25519",
    "known_hosts",
    "authorized_keys",
)

# Heuristic: commands that try to read lots of files
BULK_READ_HINTS = (
    "find", "xargs", "grep", "ripgrep", "rg",
    "cat", "sed", "awk",
)

# Heuristic: disallow shell-ish tokens even though we use argv (belt and suspenders)
BANNED_SHELL_TOKENS = (";", "&&", "||", "|", ">", "<", "$(", "`")


def _argv_has_shell_tokens(argv: List[str]) -> Optional[str]:
    for a in argv:
        for tok in BANNED_SHELL_TOKENS:
            if tok in a:
                return a
    return None


def _looks_like_bulk_tool(argv0: str) -> bool:
    # argv0 may be /usr/bin/tar or tar; check basename
    base = argv0.rsplit("/", 1)[-1]
    return base in BANNED_BULK_TOOLS


def _contains_banned_path(argv: List[str]) -> Optional[str]:
    for a in argv:
        for p in BANNED_PATH_PREFIXES:
            if a.startswith(p):
                return a
        for s in BANNED_PATH_SUBSTRINGS:
            if s in a:
                return a
    return None


def _bulk_read_heuristic(argv: List[str]) -> bool:
    # very conservative v1 heuristic
    base = argv[0].rsplit("/", 1)[-1]
    if base in BULK_READ_HINTS:
        # if any arg references risky prefixes, treat as bulk risk
        if _contains_banned_path(argv):
            return True
    return False


# -------------------------
# Gate result
# -------------------------

@dataclass(frozen=True)
class GateResult:
    allow: bool
    plan_decision: PolicyDecision
    step_decisions: List[PolicyDecision]


# -------------------------
# Capability lookup helper
# -------------------------

def build_capability_map(defs: List[CapabilityDefinition]) -> Dict[str, CapabilityDefinition]:
    m: Dict[str, CapabilityDefinition] = {}
    for d in defs:
        if d.capability_id in m:
            raise PolicyGateError(f"Duplicate capability_id: {d.capability_id}")
        m[d.capability_id] = d
    return m


# -------------------------
# Approval helper
# -------------------------

def _has_approval(
    approvals: List[ApprovalRecord],
    capability_id: Optional[str],
    step_id: Optional[str],
) -> bool:
    # v1: treat any GRANTED approval matching capability or step as sufficient
    for a in approvals:
        if a.state.value != "GRANTED":
            continue
        if step_id and a.step_id == step_id:
            return True
        if capability_id and a.capability_id == capability_id:
            return True
    return False


# -------------------------
# The non-bypassable gate
# -------------------------

def authorize_plan(
    plan: ExecutionPlan,
    capability_defs: List[CapabilityDefinition],
    cfg: ExecutionPolicyConfig,
    approvals: Optional[List[ApprovalRecord]] = None,
    created_utc: str = "unknown",
) -> GateResult:
    approvals = approvals or []
    cap_map = build_capability_map(capability_defs)

    step_decisions: List[PolicyDecision] = []
    plan_allow = True
    plan_reasons: List[str] = []

    # Global plan checks
    if plan.mode == RunMode.LIVE and not cfg.allow_live_mode:
        plan_allow = False
        plan_reasons.append("LIVE mode disabled by policy")

    if plan.target.type == TargetType.SSH:
        if not cfg.remote_allowed:
            plan_allow = False
            plan_reasons.append("Remote execution disabled by policy")
        if cfg.require_pinned_hostkey_for_remote and not plan.target.hostkey_sha256:
            plan_allow = False
            plan_reasons.append("Remote target missing pinned host key fingerprint (hostkey_sha256)")

    # Step-by-step checks
    for step in plan.steps:
        cap = cap_map.get(step.capability_id)
        if not cap:
            d = PolicyDecision(
                decision_id=f"policy:{plan.plan_id}:{step.step_id}",
                created_utc=created_utc,
                allow=False,
                reason=f"Unknown capability_id: {step.capability_id}",
                risk_level=RiskLevel.CRITICAL,
                approval_required=True,
                remote_allowed=False,
                file_transfer_allowed=False,
                capability_id=step.capability_id,
                step_id=step.step_id,
                target=plan.target,
            )
            step_decisions.append(d)
            plan_allow = False
            continue

        allow = True
        reasons: List[str] = []

        # Enforce remote constraints
        if plan.target.type == TargetType.SSH:
            if not step.remote_ok:
                allow = False
                reasons.append("Step remote_ok=false")
            if not cap.remote_safe:
                allow = False
                reasons.append("Capability remote_safe=false")

        # Enforce sudo constraints
        if step.command.sudo:
            if cfg.sudo_policy == SudoPolicy.NEVER:
                allow = False
                reasons.append("Sudo denied by policy (NEVER)")
            if not cap.requires_sudo:
                # if a step asks for sudo but capability doesn't require it, deny (prevents LLM escalation)
                allow = False
                reasons.append("Step requests sudo but capability requires_sudo=false")

            if cfg.sudo_policy == SudoPolicy.REQUIRE_APPROVAL:
                if not _has_approval(approvals, cap.capability_id, step.step_id):
                    allow = False
                    reasons.append("Sudo requires approval (missing GRANTED approval)")

        # Enforce destructive constraints
        effective_destructive = step.destructive or cap.destructive
        if effective_destructive and not cfg.allow_destructive:
            allow = False
            reasons.append("Destructive actions disabled by policy")

        # Enforce allowlisted binaries for this capability
        argv0 = step.command.argv[0]
        if cap.allowed_binaries:
            # allow either exact match or basename match if cap list uses basenames (you should prefer absolute paths)
            base0 = argv0.rsplit("/", 1)[-1]
            allowed = set(cap.allowed_binaries)
            if (argv0 not in allowed) and (base0 not in {p.rsplit('/', 1)[-1] for p in allowed}):
                allow = False
                reasons.append(f"Binary not allowlisted for capability: {argv0}")

        # Extra deny substrings configured in capability
        for s in cap.denied_argv_substrings:
            if any(s in a for a in step.command.argv):
                allow = False
                reasons.append(f"Denied argv substring matched: {s}")
                break

        # Structural safety: no shell tokens
        bad = _argv_has_shell_tokens(step.command.argv)
        if bad:
            allow = False
            reasons.append(f"Shell-like token detected in argv: {bad}")

        # Exfil guardrails (v1 conservative deny)
        if cfg.enable_exfil_guard:
            # ban bulk tools unless capability explicitly allowlists them
            if _looks_like_bulk_tool(argv0):
                allow = False
                reasons.append(f"Bulk/exfil tool blocked by exfil guard: {argv0}")

            banned_path = _contains_banned_path(step.command.argv)
            if banned_path:
                allow = False
                reasons.append(f"Sensitive path blocked by exfil guard: {banned_path}")

            if _bulk_read_heuristic(step.command.argv):
                allow = False
                reasons.append("Bulk read pattern blocked by exfil guard")

        # Approval requirement logic (risk-based)
        approval_required = (cap.risk_level in {RiskLevel.HIGH, RiskLevel.CRITICAL}) or step.command.sudo or effective_destructive
        if approval_required and not _has_approval(approvals, cap.capability_id, step.step_id):
            # You might prefer "deny until approved" even for HIGH non-sudo steps.
            allow = False
            reasons.append("Approval required (missing GRANTED approval)")

        # Decide step
        reason = "; ".join(reasons) if reasons else "Allowed by policy"
        decision = PolicyDecision(
            decision_id=f"policy:{plan.plan_id}:{step.step_id}",
            created_utc=created_utc,
            allow=allow,
            reason=reason,
            risk_level=cap.risk_level,
            approval_required=approval_required,
            remote_allowed=(plan.target.type != TargetType.SSH) or (cfg.remote_allowed and cap.remote_safe and step.remote_ok),
            file_transfer_allowed=cfg.allow_file_transfer,
            capability_id=cap.capability_id,
            step_id=step.step_id,
            target=plan.target,
        )
        step_decisions.append(decision)

        if not allow:
            plan_allow = False
            plan_reasons.append(f"{step.step_id}: {reason}")

    plan_decision = PolicyDecision(
        decision_id=f"policy:{plan.plan_id}:PLAN",
        created_utc=created_utc,
        allow=plan_allow,
        reason="; ".join(plan_reasons) if plan_reasons else "Plan allowed by policy",
        risk_level=RiskLevel.LOW if plan_allow else RiskLevel.HIGH,
        approval_required=any(d.approval_required for d in step_decisions),
        remote_allowed=(plan.target.type != TargetType.SSH) or cfg.remote_allowed,
        file_transfer_allowed=cfg.allow_file_transfer,
        capability_id=None,
        step_id=None,
        target=plan.target,
    )

    return GateResult(
        allow=plan_allow,
        plan_decision=plan_decision,
        step_decisions=step_decisions,
    )
