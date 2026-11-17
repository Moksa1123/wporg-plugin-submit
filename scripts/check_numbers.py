#!/usr/bin/env python3
"""
check_numbers.py — every number in SKILL.md and the READMEs must be registered here and be true.

skill-SOP 6-1: numbers that change (row counts, PCP version, pass counts) are not
written into SKILL.md; `wporg.py stats` prints them. The numbers that remain are
whitelisted below. Engine copied from line-api/scripts/check_numbers.py.

Rule kinds:
    preflight  "[n]" check labels: each must exist as a section of scripts/preflight.sh
    fact       computed from the data (FACTS) and compared
    fixed      numbers that do not come from data (step numbers, exit codes, dates),
               with the reason

Also checked: .claude-plugin/plugin.json version = SKILL.md frontmatter version.

Usage:
    python scripts/check_numbers.py      # exit 1 on any unregistered or wrong number
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SKILL_MD = ROOT / "SKILL.md"
PREFLIGHT = HERE / "preflight.sh"
READMES = ["README.md", "README.zh-TW.md"]
sys.path.insert(0, str(HERE))

import wporg  # noqa: E402

RULES: list[tuple[str, str, str]] = [
    (r"\[(\d+)\]", "preflight", "check label in preflight.sh"),
    (r"^version: \d+\.\d+\.\d+$", "fixed", "skill release version (frontmatter)"),
    (r"Read 2026-11-15", "fixed", "date the Handbook pages were last read; rows carry checked_on"),
    (r"(?<![\d.v])\d\. ", "fixed", "step numbers"),
    (r"exit [012]\b|\b0 errors|steps 3-4", "fixed", "validator pass criteria and step references"),
]


def _preflight_sections() -> set[str]:
    return set(re.findall(r'^echo "\[(\d+)\]', PREFLIGHT.read_text(encoding="utf-8"), re.M))


def _eval_result() -> tuple[str, str, str]:
    res = (ROOT / "evals" / "RESULTS.md").read_text(encoding="utf-8")
    m = re.search(r"計分題答對率（(\d+) 題） \| \*\*(\d+)/\d+（[^|]*\| (\d+)/\d+", res)
    return m.group(1), m.group(2), m.group(3)


_STATS: dict = {}


def _stat(key: str):
    if not _STATS:
        _STATS.update(wporg.stats())
    return _STATS[key]


FACTS = {
    "rules": lambda: _stat("rules"),
    "errors": lambda: _stat("errors"),
    "codes": lambda: _stat("codes"),
    "checks": lambda: _stat("checks"),
    "refs": lambda: _stat("refs"),
    "pending": lambda: sum(1 for r in wporg.load("pending") if r.get("status") == "open"),
    "pcp_version": lambda: re.search(r"plugin-check (\d+\.\d+\.\d+)", _stat("pcp_source")).group(1),
    "preflight_n": lambda: len(_preflight_sections()),
    "self_tests": lambda: len(re.findall(r"^[ \t]+def test_", (HERE / "test_wporg.py").read_text(encoding="utf-8"), re.M)),
    "eval_n": lambda: _eval_result()[0],
    "eval_with": lambda: _eval_result()[1],
    "eval_without": lambda: _eval_result()[2],
}

# README.md (en) and README.zh-TW.md: same facts, each language's wording.
README_RULES: list[tuple[str, str, str]] = [
    (r"(\d+) (?:review )?rules|(\d+) 條", "fact", "rules"),
    (r"(\d+) (?:result codes|Plugin Check codes|個結果代碼|個 Plugin Check 代碼)", "fact", "codes"),
    (r"(\d+) (?:checks and|項檢查、)", "fact", "checks"),
    (r"(\d+) (?:scan / PHPCS codes|個掃描／PHPCS 代碼)", "fact", "errors"),
    (r"(\d+) (?:checks on|preflight checks|項檢查；|項預檢)", "fact", "preflight_n"),
    (r"(\d+) (?:reference pages|份參考文件)", "fact", "refs"),
    (r"(\d+) rows in|共 (\d+) 筆", "fact", "pending"),
    (r"Plugin Check (\d+\.\d+\.\d+)", "fact", "pcp_version"),
    (r"(\d+) (?:offline tests|self-tests|項離線測試|項自我測試)", "fact", "self_tests"),
    (r"(?:(\d+) questions|(\d+) 題)", "fact", "eval_n"),
    (r"(?:with the skill|(?<!沒)有 skill) (\d+)/\d+", "fact", "eval_with"),
    (r"(?:with the skill|(?<!沒)有 skill) \d+/(\d+)", "fact", "eval_n"),
    (r"(?:without it|沒有 skill) (\d+)/\d+", "fact", "eval_without"),
    (r"(?:without it|沒有 skill) \d+/(\d+)", "fact", "eval_n"),
    (r"\[(\d+)\]", "preflight", "check label in preflight.sh"),
    (r"Python 3\.9\+?", "fixed", "runtime requirement (stdlib only; same floor as the sibling skills)"),
    (r"read 2026-11-15|2026-11-15 讀過", "fixed", "date the Handbook pages were last read (SKILL.md)"),
    (r"Step [1-3]", "fixed", "quick-start step numbers"),
    (r"exits? [01]\b", "fixed", "preflight exit codes"),
    (r"</?h[13]\b", "fixed", "heading tags"),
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


def check(path: Path = SKILL_MD, rules=None, allow_unused: bool = False) -> tuple[list[str], int]:
    rules = RULES if rules is None else rules
    text = path.read_text(encoding="utf-8")
    scan = _masked(text)
    sections = _preflight_sections()
    problems: list[str] = []
    covered: set[int] = set()
    for pattern, kind, arg in rules:
        found = list(re.finditer(pattern, scan, re.M))
        if not found and not allow_unused:
            problems.append(f"rule not used ({path.name} wording changed?): {pattern}")
        for m in found:
            covered.update(range(*m.span()))
            got = [g for g in m.groups() if g is not None]
            if kind == "preflight" and got and got[0] not in sections:
                problems.append(f"{path.name}: [{got[0]}] is not a check in preflight.sh (has {sorted(sections, key=int)})")
            elif kind == "fact":
                want = str(FACTS[arg]())
                for g in got:
                    if g != want:
                        problems.append(f"{path.name}: fact {arg} says {g}, data says {want}")
    line_of = lambda pos: text.count("\n", 0, pos) + 1  # noqa: E731
    for m in NUM.finditer(scan):
        if not any(i in covered for i in range(*m.span())):
            problems.append(f"{path.name} line {line_of(m.start())}: {m.group(0)} is not registered in RULES")
    return problems, sum(1 for _ in NUM.finditer(scan))


def version_problems() -> list[str]:
    skill = re.search(r"^version: (\d+\.\d+\.\d+)$", SKILL_MD.read_text(encoding="utf-8"), re.M).group(1)
    pj = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
    return [] if pj == skill else [f".claude-plugin/plugin.json version {pj}, SKILL.md is {skill}"]


def check_all() -> list[tuple[str, list[str], int]]:
    report = [("SKILL.md", *check())]
    for name in READMES:
        # each README uses its own language's wording, so a rule may be unused in one file
        report.append((name, *check(ROOT / name, README_RULES, allow_unused=True)))
    report.append(("plugin.json", version_problems(), 1))
    return report


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    bad = 0
    for name, problems, n in check_all():
        if not problems:
            print(f"{name}: all {n} numbers are registered and consistent.")
            continue
        bad += 1
        print(f"{name} has {len(problems)} number problem(s):")
        for p in problems:
            print("  ✗", p)
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
