#!/usr/bin/env python3
"""Automated, repeatable negative tests for ci-kit/check-stage0.py.

Copies the kit into a temp tree, mutates it, and asserts the fail-closed
checker behaves correctly (FAIL + non-zero exit) for each negative case. The
script itself exits 0 only if every negative behaves fail-closed; any deviation
is a FAIL of this script.

Cases:
  1. corrupt a VERSION.json hash          -> checker FAIL, exit != 0
  2. remove a declared file (bridge)      -> checker FAIL, exit != 0
  3. plant a root copy of the canonical   -> checker FAIL, exit != 0
     patch (duplicate rule)
  4. no "SKIP" (any case) in checker      -> checker output has no SKIP
     output, either mode

Stdlib-only. No network. Run:
    python3 ci-kit/test-stage0-negatives.py
"""

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHECKER = ROOT / "ci-kit" / "check-stage0.py"

cases = []  # (id, desc, ok, detail)


def record(cid, desc, ok, detail=""):
    cases.append((cid, desc, ok, detail))


def run_checker(tree, local_only=True):
    """Run the checker inside a temp tree; return (exit_code, stdout)."""
    cmd = [sys.executable, str(tree / "ci-kit" / "check-stage0.py")]
    if local_only:
        cmd.append("--local-only")
    r = subprocess.run(cmd, cwd=str(tree), capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def copy_kit(dest):
    """Copy ci-kit/ and .github/ into dest so the checker sees a full tree."""
    shutil.copytree(ROOT / "ci-kit", dest / "ci-kit")
    gh = dest / ".github"
    gh.mkdir(parents=True, exist_ok=True)
    shutil.copytree(ROOT / ".github" / "workflows", gh / "workflows")


def main():
    if not CHECKER.is_file():
        record("checker-present", "ci-kit/check-stage0.py present", False,
               f"missing: {CHECKER}")
        return finish()
    record("checker-present", "ci-kit/check-stage0.py present", True)

    # Baseline: clean tree and CRLF checkouts of the text artefacts must PASS.
    with tempfile.TemporaryDirectory() as td:
        tree = Path(td) / "base"
        copy_kit(tree)
        baseline_code, _ = run_checker(tree, local_only=True)

        crlf_tree = Path(td) / "crlf"
        copy_kit(crlf_tree)
        for rel in ("ci-kit/ie-drag-paperdoll-clean.patch", "ci-kit/drag-bridge.lua"):
            artifact = crlf_tree / rel
            data = artifact.read_bytes().replace(b"\r\n", b"\n")
            artifact.write_bytes(data.replace(b"\n", b"\r\n"))
        crlf_version = crlf_tree / "ci-kit" / "VERSION.json"
        crlf_manifest = json.loads(crlf_version.read_text())
        for key in ("canonicalPatch", "bridge"):
            crlf_manifest[key]["path"] = crlf_manifest[key]["path"].replace("/", "\\")
        for node in crlf_manifest["workflowPins"].values():
            node["path"] = node["path"].replace("/", "\\")
        crlf_version.write_text(json.dumps(crlf_manifest))
        crlf_code, _ = run_checker(crlf_tree, local_only=True)
        record("baseline-pass",
               "clean tree and CRLF artifacts/backslash paths PASS (exit 0)",
               baseline_code == 0 and crlf_code == 0,
               f"clean={baseline_code} crlf-and-backslash={crlf_code}")

        # --- Case 1: manifest mismatch and real artifact corruption fail ---
        t1 = Path(td) / "c1"
        copy_kit(t1)
        vp = t1 / "ci-kit" / "VERSION.json"
        v = json.loads(vp.read_text())
        v["canonicalPatch"]["sha256"] = "0" * 64
        vp.write_text(json.dumps(v))
        manifest_code, _ = run_checker(t1, local_only=True)

        t1_patch = Path(td) / "c1-patch-content"
        copy_kit(t1_patch)
        patch = t1_patch / "ci-kit" / "ie-drag-paperdoll-clean.patch"
        patch.write_bytes(patch.read_bytes() + b"\n# corrupted\n")
        patch_code, _ = run_checker(t1_patch, local_only=True)

        t1_bridge = Path(td) / "c1-bridge-content"
        copy_kit(t1_bridge)
        bridge = t1_bridge / "ci-kit" / "drag-bridge.lua"
        bridge.write_bytes(bridge.read_bytes() + b"\n-- corrupted\n")
        bridge_code, _ = run_checker(t1_bridge, local_only=True)
        record("neg-corrupt-hash",
               "wrong manifest hash or corrupted patch/bridge -> FAIL non-zero",
               manifest_code != 0 and patch_code != 0 and bridge_code != 0,
               f"manifest={manifest_code} patch-content={patch_code} "
               f"bridge-content={bridge_code}")

        # --- Case 2: remove a declared file (drag-bridge.lua) ---
        t2 = Path(td) / "c2"
        copy_kit(t2)
        bridge = t2 / "ci-kit" / "drag-bridge.lua"
        if bridge.is_file():
            bridge.unlink()
        code, out = run_checker(t2, local_only=True)
        record("neg-missing-file",
               "remove declared file -> FAIL non-zero",
               code != 0, f"exit={code}")

        # --- Case 3: plant a root copy of the canonical patch ---
        t3 = Path(td) / "c3"
        copy_kit(t3)
        canon = t3 / "ci-kit" / "ie-drag-paperdoll-clean.patch"
        shutil.copy2(canon, t3 / "ie-drag-paperdoll-clean.patch")
        code, out = run_checker(t3, local_only=True)
        record("neg-root-dupe",
               "root copy of canonical patch -> FAIL non-zero",
               code != 0, f"exit={code}")

        # --- Case 3b: plant a second *.patch in ci-kit (competing patch) ---
        t3b = Path(td) / "c3b"
        copy_kit(t3b)
        (t3b / "ci-kit" / "ie-drag-api-f5641620fc.patch").write_text(
            "diff --git a/fake b/fake\n")
        code, out = run_checker(t3b, local_only=True)
        record("neg-second-patch-ci-kit",
               "second *.patch in ci-kit -> FAIL non-zero",
               code != 0, f"exit={code}")

        # --- Case 3c: plant a root-level competing patch (different content) ---
        t3c = Path(td) / "c3c"
        copy_kit(t3c)
        (t3c / "competing.patch").write_text(
            "diff --git a/other b/other\n")
        code, out = run_checker(t3c, local_only=True)
        record("neg-root-competing-patch",
               "root-level competing patch -> FAIL non-zero",
               code != 0, f"exit={code}")

        # --- Case 3d: reintroduce a second patch field (apiPatch) in VERSION.json ---
        t3d = Path(td) / "c3d"
        copy_kit(t3d)
        vp3d = t3d / "ci-kit" / "VERSION.json"
        v3d = json.loads(vp3d.read_text())
        v3d["apiPatch"] = {
            "path": "ci-kit/ie-drag-api-f5641620fc.patch",
            "sha256": "e0c2dd07ebdf1db835d0d418376e6c800b2d1fc0fe54ab97671228ac19469f4f",
        }
        vp3d.write_text(json.dumps(v3d))
        code, out = run_checker(t3d, local_only=True)
        record("neg-second-patch-field",
               "apiPatch field in VERSION.json -> FAIL non-zero",
               code != 0, f"exit={code}")

        # --- Case 4: no SKIP in checker output, either mode ---
        t4 = Path(td) / "c4"
        copy_kit(t4)
        code_lo, out_lo = run_checker(t4, local_only=True)
        code_full, out_full = run_checker(t4, local_only=False)
        # Note: full mode FAILs on ie-drag-ci divergence (expected), but we
        # only assert the word SKIP is absent from the output.
        no_skip_lo = "skip" not in out_lo.lower()
        no_skip_full = "skip" not in out_full.lower()
        record("neg-no-skip-local",
               "no 'SKIP' in local-only checker output",
               no_skip_lo, "" if no_skip_lo else "found SKIP in local output")
        record("neg-no-skip-full",
               "no 'SKIP' in full-mode checker output",
               no_skip_full, "" if no_skip_full else "found SKIP in full output")

    return finish()


def finish():
    fails = [c for c in cases if not c[2]]
    print(f"\n{'=' * 72}")
    for cid, desc, ok, detail in cases:
        tag = "PASS" if ok else "FAIL"
        line = f"[{tag}] {cid}: {desc}"
        if detail:
            line += f"  -- {detail}"
        print(line)
    print("=" * 72)
    if fails:
        print(f"\nSUMMARY: FAIL ({len(fails)}/{len(cases)} negative cases misbehaved)")
        return 1
    print(f"\nSUMMARY: PASS ({len(cases)}/{len(cases)} negative cases fail-closed)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
