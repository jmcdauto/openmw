#!/usr/bin/env python3
"""Pre-flight checks for the IE drag functional-test packet.

Stdlib-only (no new dependencies). Verifies:
  1. Required packet files exist.
  2. Patch / bridge SHA256 pins in the workflows match the actual files.
  3. Both workflows parse as YAML (full parse if PyYAML is available,
     otherwise a structural sanity check).
  4. Stale marker strings are gone from workflows, or documented in
     ci-kit/DRAG-BRIDGE-GAPS.md; the unresolved TODO marker in
     ci-kit/ie-drag-paperdoll-clean.patch is resolved (or documented).
  5. ci-kit/drag-bridge.lua syntax-checked if a Lua interpreter exists.

Prints the manual checklist path and a PASS/FAIL summary.
Exit code 0 = all checks pass (SKIP allowed), 1 = any FAIL.
"""

import hashlib
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KIT = ROOT / "ci-kit"
WORKFLOWS = ROOT / ".github" / "workflows"

CHECKLIST = KIT / "FUNCTIONAL-TESTS.md"
GAPS_DOC = KIT / "DRAG-BRIDGE-GAPS.md"
PAPERDOLL_PATCH = KIT / "ie-drag-paperdoll-clean.patch"
API_PATCH = KIT / "ie-drag-api-f5641620fc.patch"
BRIDGE = KIT / "drag-bridge.lua"
WF_IE = WORKFLOWS / "openmw-ie.yml"
WF_DRAG = WORKFLOWS / "ie-drag-windows.yml"

STALE_STRINGS = ("864 ahead", "held package, not yet run")

results = []  # (status, name, detail)


def record(status, name, detail=""):
    results.append((status, name, detail))


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return path.read_text(encoding="utf-8", errors="replace")


def env_values(workflow_text):
    """Extract simple top-level `KEY: value` env-style assignments."""
    values = {}
    for line in workflow_text.splitlines():
        m = re.match(r"^\s{0,4}([A-Z_][A-Z0-9_]*):\s*(\S.*?)\s*$", line)
        if m:
            values[m.group(1)] = m.group(2)
    return values


def check_files_exist():
    for path in (PAPERDOLL_PATCH, API_PATCH, BRIDGE, CHECKLIST, GAPS_DOC, WF_IE, WF_DRAG):
        if path.is_file():
            record("PASS", f"exists: {path.relative_to(ROOT)}")
        else:
            record("FAIL", f"missing: {path.relative_to(ROOT)}")


def check_sha_pins():
    ie_env = env_values(read(WF_IE))
    drag_env = env_values(read(WF_DRAG))

    pairs = [
        (ie_env.get("PATCH_SHA256"), PAPERDOLL_PATCH,
         "openmw-ie.yml PATCH_SHA256 vs ie-drag-paperdoll-clean.patch"),
        (ie_env.get("BRIDGE_SHA256"), BRIDGE,
         "openmw-ie.yml BRIDGE_SHA256 vs drag-bridge.lua"),
    ]
    patch_file = drag_env.get("PATCH_FILE")
    if patch_file:
        resolved = (ROOT / patch_file).resolve()
        pairs.append((drag_env.get("PATCH_SHA256"), resolved,
                      f"ie-drag-windows.yml PATCH_SHA256 vs {patch_file}"))
    else:
        record("FAIL", "ie-drag-windows.yml PATCH_FILE", "not found in workflow env block")

    for pin, path, label in pairs:
        if pin is None:
            record("FAIL", label, "pin not found in workflow")
            continue
        if not path.is_file():
            record("FAIL", label, f"{path.name} missing")
            continue
        actual = sha256(path)
        if actual == pin:
            record("PASS", label, f"sha256 {actual[:16]}…")
        else:
            record("FAIL", label, f"pin {pin[:16]}… != actual {actual[:16]}…")


def check_yaml(name, text):
    try:
        import yaml  # type: ignore
    except ImportError:
        yaml = None
    if yaml is not None:
        try:
            yaml.safe_load(text)
            record("PASS", f"YAML parse: {name}", "PyYAML")
            return
        except Exception as exc:  # noqa: BLE001
            record("FAIL", f"YAML parse: {name}", f"PyYAML error: {exc}")
            return
    # Structural fallback (stdlib only): no tabs, no CRLF, plausible
    # workflow skeleton. Block scalars (`run: |`, `shell: >`) are skipped —
    # their content is arbitrary script text and is not workflow YAML lines.
    problems = []
    if "\t" in text:
        problems.append("tab character found")
    if "\r" in text:
        problems.append("CRLF found")
    in_block = False
    block_indent = 0
    for i, line in enumerate(text.splitlines(), 1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(line) - len(line.lstrip())
        if in_block:
            if indent > block_indent:
                continue  # inside a block scalar: not a workflow line
            in_block = False
        m = re.match(r"^([\w.-]+):(\s+)(\S.*)?$", stripped)
        if m and m.group(3) is not None and re.match(r"^[|>][+-]?$", m.group(3).strip()):
            in_block = True
            block_indent = indent
            continue
        if stripped.count('"') % 2 != 0 or stripped.count("'") % 2 != 0:
            problems.append(f"line {i}: unbalanced quotes")
        if not (":" in stripped or stripped.startswith("-")):
            problems.append(f"line {i}: not a mapping/list line: {stripped[:40]!r}")
    skeleton = {"name:", "on:", "jobs:", "runs-on:"}
    missing = [k for k in skeleton if k not in text]
    if missing:
        problems.append("missing key(s): " + ", ".join(missing))
    if problems:
        record("FAIL", f"YAML structural: {name}", "; ".join(problems))
    else:
        record("PASS", f"YAML structural: {name}",
               "basic structural check (PyYAML not installed)")


def check_stale_strings():
    gaps_doc = read(GAPS_DOC) if GAPS_DOC.is_file() else ""
    for wf in (WF_IE, WF_DRAG):
        text = read(wf)
        for stale in STALE_STRINGS:
            if stale in text:
                if stale in gaps_doc:
                    record("PASS", f"stale marker '{stale}' in {wf.name}",
                           "present but documented in DRAG-BRIDGE-GAPS.md")
                else:
                    record("FAIL", f"stale marker '{stale}' in {wf.name}",
                           "present and not documented in DRAG-BRIDGE-GAPS.md")
            else:
                record("PASS", f"stale marker '{stale}' in {wf.name}", "gone")


def check_todo_resolved():
    """The unresolved TODO marker is the pair of context lines (leading
    space + 8-space indent) `// TODO` / `// api["_showMouseCursor"]…`.
    As context lines they would be applied unchanged to the patched source.
    """
    text = read(PAPERDOLL_PATCH)
    lines = text.splitlines()
    unresolved = []
    for i, line in enumerate(lines):
        if re.match(r"^ {9}// TODO$", line) and i + 1 < len(lines) \
                and re.match(r'^ {9}// api\["_showMouseCursor"\]', lines[i + 1]):
            unresolved.append(i + 1)
    if unresolved:
        documented = GAPS_DOC.is_file() and "_showMouseCursor" in read(GAPS_DOC)
        if documented:
            record("PASS", "TODO marker in ie-drag-paperdoll-clean.patch",
                   f"unresolved at patch line(s) {unresolved} but documented in DRAG-BRIDGE-GAPS.md")
        else:
            record("FAIL", "TODO marker in ie-drag-paperdoll-clean.patch",
                   f"unresolved context at patch line(s) {unresolved}, not documented")
        return
    if "_showMouseCursor is intentionally not bound" in text:
        record("PASS", "TODO marker in ie-drag-paperdoll-clean.patch",
               "resolved: replacement comment present, no unresolved context")
    else:
        record("FAIL", "TODO marker in ie-drag-paperdoll-clean.patch",
               "no unresolved context, but resolution comment not found")


def check_lua_syntax():
    if not BRIDGE.is_file():
        record("SKIP", "Lua syntax: drag-bridge.lua", "file missing")
        return
    luac = shutil.which("luac")
    lua = shutil.which("lua")
    if luac:
        proc = subprocess.run(["luac", "-p", str(BRIDGE)],
                              capture_output=True, text=True)
        if proc.returncode == 0:
            record("PASS", "Lua syntax: drag-bridge.lua", "luac -p")
        else:
            record("FAIL", "Lua syntax: drag-bridge.lua",
                   (proc.stderr or "luac -p failed").strip())
        return
    if lua:
        proc = subprocess.run(
            [lua, "-e", f"assert(loadfile({str(BRIDGE)!r}))"],
            capture_output=True, text=True)
        if proc.returncode == 0:
            record("PASS", "Lua syntax: drag-bridge.lua", "lua loadfile")
        else:
            record("FAIL", "Lua syntax: drag-bridge.lua",
                   (proc.stderr or "lua loadfile failed").strip())
        return
    record("SKIP", "Lua syntax: drag-bridge.lua",
           "no lua/luac interpreter on PATH")


def main():
    record("INFO", "packet root", str(ROOT))
    check_files_exist()
    check_sha_pins()
    check_yaml("openmw-ie.yml", read(WF_IE))
    check_yaml("ie-drag-windows.yml", read(WF_DRAG))
    check_stale_strings()
    check_todo_resolved()
    check_lua_syntax()

    print()
    for status, name, detail in results:
        line = f"[{status:4}] {name}"
        if detail:
            line += f" — {detail}"
        print(line)

    failures = [r for r in results if r[0] == "FAIL"]
    print()
    print(f"Manual checklist: {CHECKLIST.relative_to(ROOT)}")
    if failures:
        print(f"SUMMARY: FAIL ({len(failures)} failing check(s))")
        return 1
    print("SUMMARY: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
