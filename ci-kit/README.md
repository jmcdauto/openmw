# CI kit rev171 (exact, fork root layout)
- `.github/workflows/openmw-ie.yml` workflow_dispatch only,
  OPENMW_REV f5641620fc052991563a42dc4b79923d0ebf1097,
  PATCH_SHA256 c3cbdc6ae12901c104058fc0c89930e6ed31207842386436edf25b04b4d3fe54,
  BRIDGE_SHA256 9525e51779eb74b2fd03bcdc920f4b890a1db2ca70d4cd444bbd57c28f073839.
  Only change vs Run14 workflow 928075b6: PATCH_SHA256 line.
- `ci-kit/ie-drag-paperdoll-clean.patch` = combined pristine->rev171
  patch (25 files, formerly ie-drag-paperdoll-barter-alt-book.patch
  c3cbdc6ae12901c104058fc0c89930e6ed31207842386436edf25b04b4d3fe54). Filename kept: workflow picks patch by this basename+pin.
- `ci-kit/drag-bridge.lua` unchanged 9525e517. `ci-kit/INSTALL-PROOF.md`
  rev171. Root `.gitattributes`: *.patch -text, ci-kit/*.patch -text.
Submit: commit these at fork root (overwrite every other
ie-drag-paperdoll-clean.patch copy too), exact bytes via git push or
Contents API base64, never web-editor paste. Then Actions ->
openmw-ie-clean -> Run workflow (new run, never re-run Run14).
Log must show VERIFY-V4, EXACT_REV=yes, PIN-MATCH, APPLIED exact.
Artifact: openmw-ie-<run_id>-<attempt> (+ openmw-ie-logs-...).
Lua/C++/CI/Jack untested until CI + Jack proof.
