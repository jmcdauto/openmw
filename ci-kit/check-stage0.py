#!/usr/bin/env python3
"""Fail-closed Stage 0 single-patch-parity checker.

Enforces that the IE drag-paperdoll kit has ONE canonical version manifest
(ci-kit/VERSION.json) and that everything agrees with it:

  * VERSION.json exists, parses, and every required field is well-formed
    (64-hex sha256, 40-hex rev).
  * Every declared file exists and its content hash equals VERSION.json.
    The patch and bridge hashes use LF-normalized bytes so CRLF checkouts are
    equivalent without masking content changes.
  * Workflow pins (OPENMW_REV / PATCH_SHA256 / BRIDGE_SHA256) in
    .github/workflows/openmw-ie.yml equal VERSION.json.
  * README hash references equal VERSION.json (a stale hash is a FAIL).
  * Single-patch parity: the canonical paperdoll patch is the ONLY *.patch
    anywhere in the repo (root, ci-kit, or elsewhere; .git excluded). No
    allowlist for a second patch. VERSION.json must not declare any patch
    field beyond the single canonicalPatch.
  * Full mode: when git refs for master and ie-drag-ci are available, the
    patch blob hash on each line equals the canonical hash; otherwise FAIL
    with both hashes printed. (Expected to FAIL on ie-drag-ci divergence until
    it adopts the canonical patch -- that is the point of fail-closed.)

MODES
  (default)   full: includes the cross-branch git-ref parity comparison.
  --local-only  verifies local files, hashes, workflow pins and README against
               VERSION.json. It does NOT run the cross-branch parity
               comparison; parity is NOT verified in this mode. It prints that
               parity was not verified. Used so the PR branch can be green
               locally while full mode honestly reports current divergence.

FAIL-CLOSED: every check is PASS or FAIL. Any missing file, missing field,
unparseable input, malformed value, hash mismatch, or unavailable ref is a
FAIL. Exit code is 0 only if every check PASSES, else 1. No outcome is left
unchecked.

Stdlib-only. No Lua syntax check is included (no Lua interpreter is assumed);
omitting it keeps the checker dependency-free with no unchecked path.

Usage:
    python3 ci-kit/check-stage0.py                 # full mode
    python3 ci-kit/check-stage0.py --local-only    # local checks; parity not verified
"""

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent.parent
KIT = ROOT / "ci-kit"
VERSION = KIT / "VERSION.json"

HEX64 = re.compile(r"^[0-9a-f]{64}$")
HEX40 = re.compile(r"^[0-9a-f]{40}$")

results = []  # (id, desc, ok, detail)


def record(cid, desc, ok, detail=""):
    results.append((cid, desc, ok, detail))


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def normalize_repo_path(path):
    """Use POSIX separators for repository-relative paths on every OS."""
    return str(path).replace("\\", "/")


def normalize_lf(data):
    """Normalize CRLF checkout bytes while preserving non-line-ending content."""
    return data.replace(b"\r\n", b"\n")


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_normalized_file(path):
    return sha256_bytes(normalize_lf(path.read_bytes()))


def extract_pin(text, key):
    """Return the value of 'key: value' (top-level env style), else None."""
    m = re.search(rf"^\s*{re.escape(key)}:\s*(\S+)\s*$", text, re.M)
    return m.group(1) if m else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local-only", action="store_true",
                    help="local checks only; cross-branch parity NOT verified")
    args = ap.parse_args()

    # ---- 1. VERSION.json exists + parses + well-formed fields ----
    if not VERSION.is_file():
        record("version-exists", "VERSION.json exists", False,
               f"missing: {VERSION}")
        return finish()
    record("version-exists", "VERSION.json exists", True)

    try:
        v = json.loads(VERSION.read_text(encoding="utf-8"))
        record("version-parse", "VERSION.json parses as JSON", True)
    except Exception as e:
        record("version-parse", "VERSION.json parses as JSON", False, str(e))
        return finish()

    required_fields = ["schema", "stage", "openmwRev", "canonicalPatch",
                       "bridge", "workflowPins", "branches", "parity",
                       "deferrals"]
    for f in required_fields:
        record(f"version-field-{f}", f"VERSION.json has field '{f}'",
               f in v, "missing" if f not in v else "")

    # FAIL if VERSION.json declares a second patch field or any other patch
    # declaration beyond the single canonicalPatch.
    patch_decl_keys = [k for k in v.keys()
                       if k != "canonicalPatch" and "patch" in k.lower()]
    record("version-no-second-patch",
           "VERSION.json declares no second patch field",
           not patch_decl_keys, f"found={patch_decl_keys}")

    if not isinstance(v.get("openmwRev"), str) or not HEX40.match(v.get("openmwRev", "")):
        record("version-openmwrev", "openmwRev is 40-hex", False,
               f"got {v.get('openmwRev')!r}")
    else:
        record("version-openmwrev", "openmwRev is 40-hex", True)

    for key in ("canonicalPatch", "bridge"):
        node = v.get(key)
        if not isinstance(node, dict) or "path" not in node or "sha256" not in node:
            record(f"version-{key}", f"{key} has path+sha256", False,
                   "malformed")
            continue
        if not HEX64.match(node.get("sha256", "")):
            record(f"version-{key}", f"{key} sha256 is 64-hex", False,
                   f"got {node.get('sha256')!r}")
        else:
            record(f"version-{key}", f"{key} sha256 is 64-hex", True)

    # ---- 2. each declared file exists + actual SHA256 == VERSION.json ----
    for key in ("canonicalPatch", "bridge"):
        node = v.get(key)
        if not isinstance(node, dict):
            continue
        rel = normalize_repo_path(node.get("path", ""))
        p = ROOT / rel
        if not p.is_file():
            record(f"file-{key}", f"{rel} exists", False, "missing file")
            continue
        actual = sha256_normalized_file(p)
        expected = node.get("sha256", "")
        record(f"file-{key}", f"{rel} LF-normalized SHA256 == VERSION.json",
               actual == expected,
               f"actual={actual} expected={expected}")

    # ---- 3. workflow pins == VERSION.json ----
    wp = v.get("workflowPins", {})
    for wfname, wfnode in wp.items():
        wfpath = ROOT / normalize_repo_path(wfnode.get("path", wfname))
        if not wfpath.is_file():
            record(f"workflow-{wfname}", f"{wfnode.get('path')} exists",
                   False, "missing file")
            continue
        text = wfpath.read_text(encoding="utf-8", errors="replace")
        for pinkey, field in (("OPENMW_REV", "openmwRev"),
                              ("PATCH_SHA256", "patchSha256"),
                              ("BRIDGE_SHA256", "bridgeSha256")):
            if field not in wfnode:
                # workflow may legitimately not pin this key; only verify when
                # VERSION declares it
                continue
            want = wfnode[field]
            got = extract_pin(text, pinkey)
            record(f"workflow-{wfname}-{pinkey}",
                   f"{wfname} {pinkey} == VERSION.json",
                   got == want, f"workflow={got} manifest={want}")

    # ---- 4. README hash references == VERSION.json (stale hash = FAIL) ----
    readme = KIT / "README.md"
    if not readme.is_file():
        record("readme-exists", "ci-kit/README.md exists", False, "missing")
    else:
        record("readme-exists", "ci-kit/README.md exists", True)
        rtext = readme.read_text(encoding="utf-8", errors="replace")
        known_good = {
            v["canonicalPatch"]["sha256"],
            v["bridge"]["sha256"],
        }
        hexes = set(re.findall(r"[0-9a-f]{64}", rtext))
        stale = sorted(h for h in hexes if h not in known_good)
        record("readme-hashes", "no stale 64-hex hash in README",
               not stale, f"stale={stale}")
        canon = v["canonicalPatch"]["sha256"]
        record("readme-canon-present", "README references canonical patch hash",
               canon in hexes,
               "" if canon in hexes else "canonical hash not found in README")

    # ---- 5. single-patch parity: canonical is the ONLY *.patch in the repo ----
    # Scan the ENTIRE repo (ci-kit + root + elsewhere, .git excluded). There
    # must be exactly ONE *.patch file and it must be the canonical patch.
    # No allowlist for a second patch. Any competing/duplicate/undeclared
    # patch anywhere is a FAIL, never left unchecked.
    def _repo_files(suffix=None):
        out = []
        for p in ROOT.rglob("*"):
            if not p.is_file():
                continue
            rel = p.relative_to(ROOT)
            if ".git" in rel.parts:
                continue
            if suffix and not p.name.endswith(suffix):
                continue
            out.append(p)
        return out

    all_patches = _repo_files(".patch")
    canon_rel = normalize_repo_path(v.get("canonicalPatch", {}).get("path", ""))
    canon_sha = v.get("canonicalPatch", {}).get("sha256", "")

    record("parity-patch-count",
           "exactly one *.patch in the whole repo",
           len(all_patches) == 1,
           f"found={[normalize_repo_path(p.relative_to(ROOT)) for p in all_patches]}")

    # the single patch must be the canonical one (by path and by sha)
    if len(all_patches) == 1:
        the_patch = all_patches[0]
        record("parity-canon-is-only-patch",
               "the sole *.patch is the canonical patch",
               normalize_repo_path(the_patch.relative_to(ROOT)) == canon_rel
               and sha256_normalized_file(the_patch) == canon_sha,
               f"path={normalize_repo_path(the_patch.relative_to(ROOT))} canon={canon_rel} "
               f"sha={sha256_normalized_file(the_patch)} canon_sha={canon_sha}")
    else:
        record("parity-canon-is-only-patch",
               "the sole *.patch is the canonical patch",
               False, "not exactly one patch; canonical presence not verified")

    # any root-level file duplicates a declared ci-kit artefact
    # (same basename or same SHA256 as canonicalPatch/bridge)
    declared = {}
    for key in ("canonicalPatch", "bridge"):
        node = v.get(key, {})
        if isinstance(node, dict) and node.get("path"):
            declared[key] = (
                PurePosixPath(normalize_repo_path(node["path"])).name,
                node.get("sha256", ""),
            )
    root_dupes = []
    for p in _repo_files():
        rel = p.relative_to(ROOT)
        # only consider files at repo root (depth 1), not inside ci-kit etc.
        if len(rel.parts) != 1:
            continue
        for key, (decl_name, decl_sha) in declared.items():
            if (p.name == decl_name or sha256_file(p) == decl_sha
                    or sha256_normalized_file(p) == decl_sha):
                root_dupes.append(
                    f"{normalize_repo_path(rel)} (matches {key} {decl_name})")
    record("parity-no-root-dupes",
           "no root-level file duplicates a declared ci-kit artefact",
           not root_dupes, f"duplicates={root_dupes}")

    # any *.patch not declared in VERSION.json -> FAIL (covers a second patch
    # even if it were somehow allowed by the count rule above)
    declared_patch_names = {
        PurePosixPath(normalize_repo_path(node["path"])).name
        for node in (v.get("canonicalPatch", {}),)
        if isinstance(node, dict) and node.get("path")
    }
    undeclared = [normalize_repo_path(p.relative_to(ROOT)) for p in all_patches
                  if p.name not in declared_patch_names]
    record("parity-no-undeclared-patch",
           "every *.patch in the repo is declared in VERSION.json",
           not undeclared, f"undeclared={undeclared}")

    # ---- 6. cross-branch git-ref parity (full mode only) ----
    if args.local_only:
        print("\n[INFO] --local-only: verifies local files, hashes, workflow "
              "pins and README against VERSION.json. Cross-branch parity "
              "comparison was NOT run; parity is NOT verified in this mode.")
    else:
        git_ok = True
        try:
            subprocess.run(["git", "rev-parse", "--git-dir"], cwd=ROOT,
                           check=True, capture_output=True)
        except Exception:
            git_ok = False
        if not git_ok:
            record("parity-git-refs", "git repo available for ref comparison",
                   False, "not a git checkout")
        else:
            canon_sha = v.get("canonicalPatch", {}).get("sha256", "")
            for line in ("master", "ie-drag-ci"):
                node = v.get("branches", {}).get(line, {})
                ref = node.get("tip")
                if not ref:
                    record(f"parity-{line}", f"{line} ref recorded in manifest",
                           False, "no tip in VERSION.json")
                    continue
                try:
                    blob = subprocess.run(
                        ["git", "show", f"{ref}:ci-kit/ie-drag-paperdoll-clean.patch"],
                        cwd=ROOT, check=True, capture_output=True)
                    line_sha = sha256_bytes(normalize_lf(blob.stdout))
                except Exception as e:
                    record(f"parity-{line}",
                           f"{line} patch blob hash == canonical",
                           False, f"ref unavailable: {e}")
                    continue
                record(f"parity-{line}",
                       f"{line} patch blob hash == canonical",
                       line_sha == canon_sha,
                       f"line={line_sha} canonical={canon_sha}")

    return finish()


def finish():
    fails = [r for r in results if not r[2]]
    print(f"\n{'=' * 72}")
    for cid, desc, ok, detail in results:
        tag = "PASS" if ok else "FAIL"
        line = f"[{tag}] {cid}: {desc}"
        if detail:
            line += f"  -- {detail}"
        print(line)
    print("=" * 72)
    if fails:
        print(f"\nSUMMARY: FAIL ({len(fails)}/{len(results)} checks failed)")
        print("FAIL-CLOSED: any FAIL means the kit is not in a verified "
              "single-patch-parity state.")
        return 1
    print(f"\nSUMMARY: PASS ({len(results)}/{len(results)} checks passed)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
