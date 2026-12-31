# CI kit rev171 (exact, fork root layout)
- `.github/workflows/openmw-ie.yml` workflow_dispatch only,
  OPENMW_REV f5641620fc052991563a42dc4b79923d0ebf1097,
  PATCH_SHA256 9beca51f02d2bf8fa64348296d85fa8186412f951043900fcf5a2251c5fbbf04,
  BRIDGE_SHA256 9beca51f02d2bf8fa64348296d85fa8186412f951043900fcf5a2251c5fbbf04.
  Only change vs Run14 workflow 928075b6: PATCH_SHA256 line.
- `ci-kit/ie-drag-paperdoll-clean.patch` = combined pristine->rev171
  patch (24 files, formerly ie-drag-paperdoll-barter-alt-book.patch
  9beca51f02d2bf8fa64348296d85fa8186412f951043900fcf5a2251c5fbbf04). Filename kept: workflow picks patch by this basename+pin.
- `ci-kit/drag-bridge.lua` unchanged 9525e517. `ci-kit/INSTALL-PROOF.md`
  rev171. Root `.gitattributes`: *.patch -text, ci-kit/*.patch -text.
Submit: commit these at fork root (overwrite every other
ie-drag-paperdoll-clean.patch copy too), exact bytes via git push or
Contents API base64, never web-editor paste. Then Actions ->
openmw-ie-clean -> Run workflow (new run, never re-run Run14).
Log must show VERIFY-V4, EXACT_REV=yes, PIN-MATCH, APPLIED exact.
Artifact: openmw-ie-<run_id>-<attempt> (+ openmw-ie-logs-...).
Lua/C++/CI/Jack untested until CI + Jack proof.
