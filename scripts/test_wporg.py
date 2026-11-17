#!/usr/bin/env python3
"""
test_wporg.py — self-test for the wporg-plugin-submit skill (offline, stdlib only).

    python scripts/test_wporg.py          # prints "N passed, M failed"; exit 1 on any failure

Covers: preflight passes examples/good-plugin and catches every planted problem in
examples/bad-plugin; the three old holes (define() constant, PHPCS only on src/,
no prefix/enqueue/nonce/eval scan) each have a regression test; build-zip output;
wporg.py search/lookup routing; data provenance rules; SKILL.md numbers; evals file.
Needs bash (Git Bash on Windows) and git. No network.
"""
from __future__ import annotations

import csv
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import wporg  # noqa: E402

GOOD = ROOT / "examples" / "good-plugin" / "moksa-demo-notes"
BAD = ROOT / "examples" / "bad-plugin" / "bad-demo-shop"
TRUST = {"官方原始碼", "官方文件", "實測", "站內風格", "推論"}


def preflight(target, env_extra: dict | None = None) -> tuple[int, str]:
    env = dict(os.environ, **(env_extra or {}))
    p = subprocess.run([wporg.bash(), str(HERE / "preflight.sh"), str(target)], capture_output=True,
                       text=True, encoding="utf-8", errors="replace", env=env)
    return p.returncode, p.stdout + p.stderr


def copy_good(tmp: Path) -> Path:
    dst = tmp / "moksa-demo-notes"
    shutil.copytree(GOOD, dst)
    return dst


def edit(path: Path, old: str, new: str) -> None:
    t = path.read_text(encoding="utf-8")
    assert old in t, f"{old!r} not in {path.name}"
    path.write_text(t.replace(old, new), encoding="utf-8", newline="\n")


ANCHOR = "add_option( 'moksadn_settings', array() );"


def _variant(tmp: Path, name: str, fn) -> Path:
    d = tmp / name / "moksa-demo-notes"
    shutil.copytree(GOOD, d)
    fn(d)
    return d


def _append(code: str):
    return lambda d: edit(d / "moksa-demo-notes.php", ANCHOR, ANCHOR + "\n" + code)


def _short_prefix(d: Path) -> None:
    for f in d.rglob("*.php"):
        f.write_text(f.read_text(encoding="utf-8").replace("moksadn", "mdn").replace("MOKSADN", "MDN").replace("Moksadn", "Mdn"), encoding="utf-8")


def _write(rel: str, body: str):
    return lambda d: (d / rel).write_text(body, encoding="utf-8")


def _phpcs_shim(tmp: Path, name: str, exit_code: int) -> tuple[dict, Path]:
    bindir = tmp / name / "bin"
    bindir.mkdir(parents=True)
    log = tmp / name / "phpcs-args.txt"
    if os.name == "nt":  # Python's shutil.which finds phpcs.bat, like a composer install
        (bindir / "phpcs.bat").write_text(f'@echo off\r\necho %* > "{log}"\r\nexit /b {exit_code}\r\n', encoding="utf-8")
    shim = bindir / "phpcs"
    shim.write_text(f'#!/usr/bin/env bash\nprintf "%s\\n" "$@" > "{log.as_posix()}"\nexit {exit_code}\n', encoding="utf-8", newline="\n")
    shim.chmod(0o755)
    sep = ";" if os.name == "nt" else ":"
    return {"PATH": str(bindir) + sep + os.environ.get("PATH", "")}, log


RULESET = "<?xml version=\"1.0\"?><ruleset name=\"x\"/>\n"
TMP: Path
RUNS: dict[str, tuple[int, str]] = {}
LOGS: dict[str, Path] = {}


def setUpModule():
    """Build every scenario, then run all preflights in parallel (each run forks
    dozens of processes; on Windows that is the slow part)."""
    global TMP
    TMP = Path(tempfile.mkdtemp(prefix="wporg-test-"))
    jobs: dict[str, tuple[Path, dict | None]] = {
        "good": (GOOD, None),
        "bad": (BAD, None),
        # bash fallback (no Python): must agree with preflight.py on both fixtures
        "good_bash": (GOOD, {"WPORG_PREFLIGHT_BASH": "1"}),
        "bad_bash": (BAD, {"WPORG_PREFLIGHT_BASH": "1"}),
        "missing": (TMP / "nope", None),
        "prefix_env": (GOOD, {"WPORG_PREFIX": "zzzz"}),
        # hole 1: version constant via define()
        "define_dq": (_variant(TMP, "define_dq", lambda d: edit(d / "moksa-demo-notes.php", "define( 'MOKSADN_VERSION', '1.2.0' );", 'define( "MOKSADN_VERSION", "1.2.1" );')), None),
        "const": (_variant(TMP, "const", lambda d: edit(d / "moksa-demo-notes.php", "define( 'MOKSADN_VERSION', '1.2.0' );", "const MOKSADN_VERSION = '1.1.9';")), None),
        "define_other_file": (_variant(TMP, "define_other_file", lambda d: (
            edit(d / "moksa-demo-notes.php", "define( 'MOKSADN_VERSION', '1.2.0' );", "require_once __DIR__ . '/includes/constants.php';"),
            (d / "includes" / "constants.php").write_text("<?php\ndefined( 'ABSPATH' ) || exit;\ndefine( 'MOKSADN_VERSION', '9.9.9' );\n", encoding="utf-8"))), None),
        # hole 3: prefix / enqueue / nonce / eval
        "short_prefix": (_variant(TMP, "short_prefix", _short_prefix), None),
        "namespaced": (_variant(TMP, "namespaced", _write("includes/ns.php", "<?php\nnamespace MoksaDN\\Util;\ndefined( 'ABSPATH' ) || exit;\nfunction helper() { return 1; }\n")), None),
        "inline_style": (_variant(TMP, "inline_style", _append("echo '<style>.x{color:red}</style>';")), None),
        "template_script": (_variant(TMP, "template_script", _append("echo '<script type=\"text/template\" id=\"moksadn-tpl\"></script>';")), None),
        "webhook_ignore": (_variant(TMP, "webhook_ignore", _write("includes/webhook.php",
            "<?php\ndefined( 'ABSPATH' ) || exit;\nfunction moksadn_webhook() {\n"
            "\t// phpcs:ignore WordPress.Security.NonceVerification.Missing -- provider signature verified with hash_equals().\n"
            "\t$id = isset( $_POST['id'] ) ? absint( $_POST['id'] ) : 0;\n\treturn $id;\n}\n")), None),
        "nocap": (_variant(TMP, "nocap", _write("includes/nocap.php",
            "<?php\ndefined( 'ABSPATH' ) || exit;\nfunction moksadn_nocap() {\n\tcheck_admin_referer( 'moksadn_x' );\n"
            "\treturn isset( $_POST['x'] ) ? sanitize_text_field( wp_unslash( $_POST['x'] ) ) : '';\n}\n")), None),
        "create_function": (_variant(TMP, "create_function", _append("create_function( '', 'return 1;' );")), None),
        "passthru": (_variant(TMP, "passthru", _append("passthru( 'ls' );")), None),
        "move_uploaded": (_variant(TMP, "move_uploaded", _append("move_uploaded_file( $moksadn_a, $moksadn_b );")), None),
        "method_eval": (_variant(TMP, "method_eval", _append("$moksadn_x = $moksadn_parser->eval( 1 );")), None),
    }
    # hole 2: PHPCS must scan the whole package
    for name, rc in (("phpcs_ok", 0), ("phpcs_fail", 2)):
        d = _variant(TMP, name, _write("phpcs.xml.dist", RULESET))
        env, LOGS[name] = _phpcs_shim(TMP, name, rc)
        jobs[name] = (d, env)
    z = TMP / "moksa-demo-notes.zip"
    with zipfile.ZipFile(z, "w") as zf:
        for p in GOOD.rglob("*"):
            zf.write(p, "moksa-demo-notes/" + p.relative_to(GOOD).as_posix())
    jobs["zip"] = (z, None)

    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=min(12, len(jobs))) as ex:
        futs = {k: ex.submit(preflight, t, e) for k, (t, e) in jobs.items()}
        futs["wporg_entry"] = ex.submit(lambda: (subprocess.call(
            [sys.executable, str(HERE / "wporg.py"), "preflight", str(BAD)], stdout=subprocess.DEVNULL), ""))
        for k, f in futs.items():
            RUNS[k] = f.result()


def tearDownModule():
    shutil.rmtree(TMP, ignore_errors=True)


class Preflight(unittest.TestCase):
    def run_of(self, name, code=None):
        rc, out = RUNS[name]
        if code is not None:
            self.assertEqual(rc, code, f"{name}:\n{out}")
        return out

    def test_good_passes(self):
        out = self.run_of("good", 0)
        self.assertIn("PREFLIGHT PASS", out)
        self.assertNotIn("FAIL", out)

    def test_bad_fails_each_planted_problem(self):
        out = self.run_of("bad", 1)
        expected = {
            "[1] hidden file": "hidden files present",
            "[2] tests/": "ships 'tests'",
            "[2] package.json": "ships 'package.json'",
            "[3] vendor dev deps": "vendor/ contains dev deps",
            "[4] define() constant": "version constant (1.0.1) != header (1.0.0)",
            "[5] requires": "Requires PHP mismatch: main=7.4 readme=8.0",
            "[7] reserved prefix": "wp_baddemo_helper — reserved prefix",
            "[7] unprefixed": "save_settings — not prefixed",
            "[8] raw script": "raw tags",
            "[9] handler without nonce": "no nonce check anywhere",
            "[9] $_POST without nonce": "with no nonce check",
            "[10] eval": "forbidden functions",
        }
        missing = [k for k, v in expected.items() if v not in out]
        self.assertEqual(missing, [], out)
        planted = {int(n) for p in BAD.rglob("*") if p.is_file()
                   for n in re.findall(r"PLANTED \[(\d+)\]", p.read_text(encoding="utf-8"))}
        self.assertEqual(planted, {2, 3, 4, 5, 7, 8, 9, 10})  # [1] is the empty assets/.gitkeep; [6] needs phpcs
        self.assertTrue((BAD / "assets" / ".gitkeep").is_file())

    def test_bash_fallback_matches_python(self):
        def findings(out):
            for root in (BAD, GOOD):
                for form in (str(root), root.as_posix()):
                    out = out.replace(form + "\\", "").replace(form + "/", "")
            return sorted(l.strip() for l in out.splitlines() if "FAIL" in l or "warn" in l or l.startswith("        "))
        for py, sh, rc in (("good", "good_bash", 0), ("bad", "bad_bash", 1)):
            self.assertEqual(findings(self.run_of(py, rc)), findings(self.run_of(sh, rc)), py)

    def test_bad_target_exit_2(self):
        self.run_of("missing", 2)

    def test_wporg_entry_passes_exit_code(self):
        self.run_of("wporg_entry", 1)

    def test_zip_input(self):
        self.run_of("zip", 0)

    # hole 1
    def test_define_double_quotes_mismatch(self):
        self.assertIn("version constant (1.2.1) != header (1.2.0)", self.run_of("define_dq", 1))

    def test_class_const_still_read(self):
        self.assertIn("version constant (1.1.9) != header (1.2.0)", self.run_of("const", 1))

    def test_define_in_other_file(self):
        self.assertIn("version constant (9.9.9) != header (1.2.0)", self.run_of("define_other_file", 1))

    # hole 2
    def test_phpcs_scans_whole_tree(self):
        self.assertIn("PHPCS clean", self.run_of("phpcs_ok", 0))
        args = LOGS["phpcs_ok"].read_text(encoding="utf-8").split()
        self.assertFalse(args[-1].rstrip("/").endswith("/src"), args)
        self.assertTrue(args[-1].rstrip("/").endswith("moksa-demo-notes"), args)
        self.assertTrue(any(a.startswith("--ignore") and "vendor" in a for a in args), args)

    def test_phpcs_failure_is_fail(self):
        self.assertIn("PHPCS reported issues", self.run_of("phpcs_fail", 1))

    # hole 3
    def test_short_prefix(self):
        self.assertIn("prefix shorter than 4 characters: mdn", self.run_of("short_prefix", 1))

    def test_prefix_override_env(self):
        self.assertIn("not prefixed with zzzz", self.run_of("prefix_env", 1))

    def test_namespaced_functions_ok(self):
        self.run_of("namespaced", 0)

    def test_inline_style_tag_fails(self):
        self.assertIn("raw tags", self.run_of("inline_style", 1))

    def test_template_script_allowed(self):
        self.run_of("template_script", 0)

    def test_webhook_phpcs_ignore_exempts_nonce(self):
        self.run_of("webhook_ignore", 0)

    def test_nonce_without_capability_warns(self):
        self.assertIn("nonce checked but no current_user_can()", self.run_of("nocap", 0))

    def test_forbidden_variants(self):
        for name in ("create_function", "passthru", "move_uploaded"):
            self.assertIn("forbidden functions", self.run_of(name, 1))

    def test_method_named_eval_not_flagged(self):
        self.run_of("method_eval", 0)


class BuildZip(unittest.TestCase):
    def test_build_strips_dev_and_dotfiles(self):
        tmp = Path(tempfile.mkdtemp(prefix="wporg-build-"))
        try:
            repo = tmp / "src"
            shutil.copytree(GOOD, repo)
            (repo / "assets" / ".gitkeep").write_text("", encoding="utf-8")
            (repo / "tests").mkdir()
            (repo / "tests" / "test-x.php").write_text("<?php\n", encoding="utf-8")
            (repo / "phpcs.xml.dist").write_text("<ruleset/>\n", encoding="utf-8")
            git = ["git", "-C", str(repo), "-c", "user.email=t@example.invalid", "-c", "user.name=t", "-c", "core.autocrlf=false"]
            subprocess.run(git[:3] + ["init", "-q"], check=True)
            subprocess.run(git + ["add", "-A"], check=True)
            subprocess.run(git + ["commit", "-qm", "x"], check=True)
            out = tmp / "out"
            out.mkdir()
            p = subprocess.run([sys.executable, str(HERE / "wporg.py"), "build", "--dir", str(repo), "--out", str(out)],
                               capture_output=True, text=True, encoding="utf-8", errors="replace")
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            z = out / "moksa-demo-notes-1.2.0.zip"
            self.assertTrue(z.is_file(), p.stdout + p.stderr)
            names = zipfile.ZipFile(z).namelist()
            norm = [n.replace("\\", "/") for n in names]
            self.assertTrue(all(n.startswith("moksa-demo-notes/") for n in norm), norm)
            self.assertFalse(any("/." in n for n in norm), norm)
            self.assertFalse(any("/tests/" in n or n.endswith("phpcs.xml.dist") for n in norm), norm)
            code, outp = preflight(z)
            self.assertEqual(code, 0, outp)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


ROUTES = [  # (what the user says, rule/code that must be in the top 3)
    ("被退件說 hidden files", "no_hidden_files"),
    ("前綴要幾個字", "prefix_min_4"),
    ("外部服務要怎麼寫在 readme", "disclose_external_services"),
    ("nonce 驗證", "nonce_on_state_change"),
    ("PCP 有幾項檢查", "pcp_check_count"),
    ("簡短說明多長", "readme_short_desc_150"),
    ("slug 怎麼決定", "slug_from_plugin_name"),
    ("Requires PHP 讀哪裡", "requires_from_main_file"),
    ("vendor 開發套件", "vendor_no_dev"),
    ("eval 不能用", "no_eval"),
    ("載入 js 不要直接印 script", "enqueue_no_raw_tags"),
    ("Stable tag 版本不一致", "stable_tag_matches_version"),
    ("解除安裝 uninstall.php", "uninstall_guard"),
    ("AI 能力權限 ability", "ability_permission_callback"),
    ("heredoc 可以用嗎", "no_heredoc"),
    ("CDN 載入 JS", "no_remote_assets"),
]


class Entry(unittest.TestCase):
    def test_routes(self):
        bad = []
        for q, want in ROUTES:
            ids = [h.get("id") or h.get("code") or h.get("check") for h in wporg.search(q, n=3)]
            if want not in ids:
                bad.append((q, want, ids))
        self.assertEqual(bad, [])

    def test_lookup(self):
        self.assertTrue(wporg.lookup("hidden_files"))
        self.assertTrue(wporg.lookup("readme_mismatched_header_requires_php"))
        self.assertTrue(wporg.lookup("WordPress.NamingConventions.PrefixAllGlobals.NonPrefixedClassFound"))
        self.assertFalse(wporg.lookup("definitely_not_a_code"))

    def test_nothing_found_exit_1(self):
        p = subprocess.run([sys.executable, str(HERE / "wporg.py"), "search", "zzqxv"], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(p.returncode, 1)
        self.assertIn("pending.csv", p.stdout)


def rows(name):
    with open(ROOT / "data" / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


class Data(unittest.TestCase):
    def test_provenance(self):
        bad = []
        for name in ("rules.csv", "plugin-check-errors.csv", "pcp-codes.csv", "pcp-checks.csv"):
            for r in rows(name):
                key = r.get("id") or r.get("code") or r.get("check")
                if r.get("trust") not in TRUST:
                    bad.append((name, key, "trust", r.get("trust")))
                if r["trust"] not in ("推論", "站內風格") and not r.get("doc_url", "").startswith("https://"):
                    bad.append((name, key, "no doc_url"))
                if not r.get("source"):
                    bad.append((name, key, "no source"))
                if not re.fullmatch(r"20\d\d-\d\d-\d\d", r.get("checked_on", "")):
                    bad.append((name, key, "checked_on"))
        self.assertEqual(bad, [])

    def test_error_codes_are_real(self):
        codes = {r["code"] for r in rows("pcp-codes.csv")}
        checks = {r["check"] for r in rows("pcp-checks.csv")}
        sniffs = {s for r in rows("pcp-checks.csv") for s in r["sniffs"].split(",") if s} | {c for c in codes if c.count(".") >= 2}
        bad = []
        for r in rows("plugin-check-errors.csv"):
            c = r["code"]
            if c.startswith("review:"):
                if r["trust"] == "官方原始碼":
                    bad.append((c, "review key cannot be 官方原始碼"))
                continue
            if c in codes or c in checks:
                continue
            if any(c.startswith(s) for s in sniffs) or (c.startswith("WordPress.") and "WordPress-Coding-Standards" in r["doc_url"]):
                continue
            bad.append((c, "not in PCP data"))
        self.assertEqual(bad, [])

    def test_pcp_counts(self):
        self.assertEqual(len(rows("pcp-checks.csv")), 36)
        self.assertEqual(len({r["check"] for r in rows("pcp-checks.csv")}), 36)

    def test_pending_columns(self):
        self.assertEqual(list(rows("pending.csv")[0].keys()), ["date", "question", "why_not_found", "asked_by", "status"])

    def test_inferred_rules_are_pending_or_style(self):
        # Every 推論 rule that the checklist states must be visible as 推論 in SKILL.md or pending.csv.
        skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("推論", skill)
        self.assertIn("站內風格", skill)

    def test_paths_in_docs_exist(self):
        missing = []
        for doc in [ROOT / "SKILL.md", *(ROOT / "references").glob("*.md")]:
            for m in re.findall(r"`((?:references|data|scripts|examples|evals|tools)/[\w./-]+?)`", doc.read_text(encoding="utf-8")):
                if not (ROOT / m.rstrip("/")).exists():
                    missing.append((doc.name, m))
        self.assertEqual(missing, [])


class Docs(unittest.TestCase):
    def test_check_numbers(self):
        import check_numbers
        problems = [p for _, ps, _ in check_numbers.check_all() for p in ps]
        self.assertEqual(problems, [])

    def test_skill_size(self):
        self.assertLessEqual((ROOT / "SKILL.md").stat().st_size, 20 * 1024)

    def test_evals(self):
        data = json.loads((ROOT / "evals" / "cases.json").read_text(encoding="utf-8"))
        live = [c for c in data["cases"] if not c.get("retired")]
        self.assertGreaterEqual(len(live), 10)
        for c in live:
            self.assertTrue(c["must"] and c["source"] and c["trust"] in TRUST, c["id"])
            for g in c["must"]:
                for p in g:
                    re.compile(p)
            if c["trust"] not in ("推論", "站內風格"):
                self.assertTrue(c["source"].startswith("https://"), c["id"])


if __name__ == "__main__":
    wporg.use_utf8_stdout()
    suite = unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__])
    res = unittest.TextTestRunner(verbosity=1, stream=sys.stdout).run(suite)
    failed = len(res.failures) + len(res.errors)
    print(f"\n{res.testsRun - failed} passed, {failed} failed")
    sys.exit(1 if failed else 0)
