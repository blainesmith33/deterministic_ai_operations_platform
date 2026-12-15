#!/usr/bin/env python3
"""Patch fixes.py to handle normalized tuples with >2 fields.

This replaces the fragile list-comprehension that assumes:
  normalized == [(something, argv), ...]

with a robust loop that supports:
  - (step, argv)
  - (step, label, argv)
  - (step, label, argv, hash, ...)
  - dict items with an 'argv' field

Run from your ai-agent/ directory:
  python patch_fixes_planned_argvs.py
"""

from __future__ import annotations

from pathlib import Path
import re
import sys

FIXES = Path("fixes.py")

OLD_RE = re.compile(
    r"""(?m)^(?P<indent>\s*)planned_argvs\s*=\s*\[\(\(\[\"sudo\"\]\s*\+\s*argv\)\s*if\s*cap_wants_sudo\s*else\s*argv\)\s*for\s*[^\n]*\]\s*$"""
)

REPLACEMENT = """{indent}planned_argvs = []
{indent}for item in normalized:
{indent}    # normalized may be (step, argv) OR (step, label, argv) OR more fields.
{indent}    # In all supported tuple/list forms, argv is the *last* element.
{indent}    if isinstance(item, dict):
{indent}        argv = item.get("argv")
{indent}    else:
{indent}        argv = item[-1]
{indent}    if not isinstance(argv, list):
{indent}        raise TypeError(f"normalized item does not contain argv list: {item!r}")
{indent}    planned_argvs.append((["sudo"] + argv) if cap_wants_sudo else argv)
"""

def main() -> None:
    if not FIXES.exists():
        print("ERROR: fixes.py not found (run this from your ai-agent/ directory).")
        sys.exit(2)

    txt = FIXES.read_text(encoding="utf-8")
    m = OLD_RE.search(txt)
    if not m:
        print("ERROR: Could not find the planned_argvs list-comprehension to patch.")
        print("Search for 'planned_argvs' in fixes.py and paste ~20 lines around it.")
        sys.exit(3)

    indent = m.group("indent")
    new_block = REPLACEMENT.format(indent=indent)

    new_txt = txt[: m.start()] + new_block + txt[m.end() :]

    FIXES.write_text(new_txt, encoding="utf-8")
    print("OK: patched fixes.py planned_argvs extraction to support multi-field normalized tuples.")

if __name__ == "__main__":
    main()
