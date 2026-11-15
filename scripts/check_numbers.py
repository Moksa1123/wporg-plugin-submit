#!/usr/bin/env python3
"""
check_numbers.py — every number in SKILL.md must be registered here and be true.

skill-SOP 6-1: numbers that change (row counts, PCP version, pass counts) are not
written into SKILL.md; `wporg.py stats` prints them. The numbers that remain are
whitelisted below. Engine copied from line-api/scripts/check_numbers.py.

Rule kinds:
    preflight  "[n]" check labels: each must exist as a section of scripts/preflight.sh
    fixed      numbers that do not come from data (step numbers, exit codes, dates),
               with the reason

Usage:
    python scripts/check_numbers.py      # exit 1 on any unregistered or wrong number
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL_MD = HERE.parent / "SKILL.md"
PREFLIGHT = HERE / "preflight.sh"

RULES: list[tuple[str, str, str]] = [
    (r"\[(\d+)\]", "preflight", "check label in preflight.sh"),
    (r"^version: \d+\.\d+\.\d+$", "fixed", "skill release version (frontmatter)"),
    (r"Read 2026-11-15", "fixed", "date the Handbook pages were last read; rows carry checked_on"),
    (r"(?<![\d.v])\d\. ", "fixed", "step numbers"),
    (r"exit [012]\b|\b0 errors|steps 3-4", "fixed", "validator pass criteria and step references"),
]

NUM = re.compile(r"\d+(?:[.,]\d+)*")
_MASKS = [
    re.compile(r"^```.*?^```", re.S | re.M),   # code blocks
    re.compile(r"`[^`\n]+`"),                  # inline code
    re.compile(r"\]\([^)\n]*\)"),              # markdown link targets
    re.compile(r"https?://[^\s)）（，、|]+"),    # URLs
]


def _masked(text: str) -> str:
    for rx in _MASKS:
        text = rx.sub(lambda m: re.sub(r"[^\n]", " ", m.group(0)), text)
    return text


def check(path: Path = SKILL_MD) -> tuple[list[str], int]:
    text = path.read_text(encoding="utf-8")
    scan = _masked(text)
    sections = set(re.findall(r'^echo "\[(\d+)\]', PREFLIGHT.read_text(encoding="utf-8"), re.M))
    problems: list[str] = []
    covered: set[int] = set()
    for pattern, kind, _why in RULES:
        found = list(re.finditer(pattern, scan, re.M))
        if not found:
            problems.append(f"rule not used (SKILL.md wording changed?): {pattern}")
        for m in found:
            covered.update(range(*m.span()))
            if kind == "preflight" and m.group(1) not in sections:
                problems.append(f"[{m.group(1)}] is not a check in preflight.sh (has {sorted(sections, key=int)})")
    line_of = lambda pos: text.count("\n", 0, pos) + 1  # noqa: E731
    for m in NUM.finditer(scan):
        if not any(i in covered for i in range(*m.span())):
            problems.append(f"line {line_of(m.start())}: {m.group(0)} is not registered in RULES")
    return problems, sum(1 for _ in NUM.finditer(scan))


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    problems, n = check()
    if not problems:
        print(f"All {n} numbers in SKILL.md are registered and consistent.")
        return 0
    print(f"SKILL.md has {len(problems)} number problem(s):")
    for p in problems:
        print("  ✗", p)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
