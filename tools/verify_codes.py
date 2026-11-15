#!/usr/bin/env python3
"""
verify_codes.py — check every `code` in data/plugin-check-errors.csv against the
real Plugin Check and WordPress Coding Standards sources.

Maintainer tool. Usage:
    git clone --depth 1 https://github.com/WordPress/plugin-check.git <pcp>
    git clone --depth 1 https://github.com/WordPress/WordPress-Coding-Standards.git <wpcs>
    python tools/verify_codes.py <pcp> <wpcs>

For each code it prints one of:
    pcp-code   a literal result code in PCP (also in data/pcp-codes.csv)
    pcp-check  a PCP check slug (data/pcp-checks.csv)
    sniff      Standard.Category.Sniff[.Code] whose sniff file exists and, when a
               code part is given, contains that code string
    NOT FOUND  nothing in either source: the row must be trust 推論 / 站內風格
Exit 1 when a row marked 官方原始碼 resolves to NOT FOUND.
"""
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"


def sniff_file(code: str, roots: list[Path]) -> tuple[Path | None, str]:
    parts = code.split(".")
    if len(parts) < 3:
        return None, ""
    std, cat, sniff = parts[:3]
    tail = ".".join(parts[3:])
    for r in roots:
        for base in (r / std / "Sniffs", r / "phpcs-sniffs" / std / "Sniffs"):
            p = base / cat / f"{sniff}Sniff.php"
            if p.is_file():
                return p, tail
    return None, tail


def resolve(code: str, pcp: Path, wpcs: Path, pcp_codes: set, pcp_checks: set) -> str:
    if code in pcp_codes:
        return "pcp-code"
    if code in pcp_checks:
        return "pcp-check"
    if code.startswith("review:"):
        return "review (manual-review key, no scanner code; cite the Handbook)"
    if ".".join(code.split(".")[:3]) in pcp_codes:
        return "pcp ruleset sniff (" + ".".join(code.split(".")[:3]) + ")"
    p, tail = sniff_file(code, [pcp, wpcs])
    if p is None:
        return "NOT FOUND"
    if not tail:
        return f"sniff ({p.relative_to(p.parents[3]).as_posix()})"
    src = p.read_text(encoding="utf-8", errors="ignore")
    # Codes are often built from pieces ('obfuscation' . '_' . $name); accept when every
    # underscore-separated piece of the code appears as text in the sniff or its parent.
    parent = src
    for anc in p.parents[1].rglob("*.php"):
        if anc.name.startswith("Abstract") or anc.name.endswith("Helper.php"):
            parent += anc.read_text(encoding="utf-8", errors="ignore")
    if f"'{tail}'" in src or all(piece in parent for piece in tail.split("_")):
        return f"sniff ({p.name}: {tail})"
    # Built as 'Prefix' . ucfirst( $param ): accept when a quoted literal is a prefix of the code.
    for lit in re.findall(r"'([A-Z][A-Za-z]+)'\s*\.\s*ucfirst", src):
        if tail.startswith(lit):
            return f"sniff ({p.name}: {lit} + ucfirst(param))"
    return f"NOT FOUND (sniff {p.name} exists, code {tail!r} not in it)"


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    pcp, wpcs = Path(sys.argv[1]), Path(sys.argv[2])
    pcp_codes = {r["code"] for r in csv.DictReader(open(DATA / "pcp-codes.csv", encoding="utf-8"))}
    pcp_checks = {r["check"] for r in csv.DictReader(open(DATA / "pcp-checks.csv", encoding="utf-8"))}
    bad = 0
    for r in csv.DictReader(open(DATA / "plugin-check-errors.csv", encoding="utf-8")):
        got = resolve(r["code"], pcp, wpcs, pcp_codes, pcp_checks)
        flag = ""
        if (got.startswith("NOT FOUND") or got.startswith("review")) and r.get("trust") == "官方原始碼":
            flag = "  <-- marked 官方原始碼"
            bad += 1
        elif got.startswith("NOT FOUND"):
            flag = "  <-- not a real code: rename to review:<key>"
            bad += 1
        print(f"{r['code']:<62} {r.get('trust', ''):<6} {got}{flag}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
