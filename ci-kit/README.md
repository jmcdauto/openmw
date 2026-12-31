# CI kit exhaustive API successor rev172 (exact, fork root layout)
- `.github/workflows/openmw-ie.yml` workflow_dispatch only,
  OPENMW_REV f5641620fc052991563a42dc4b79923d0ebf1097,
  PATCH_SHA256 a3cd16bf56543b6230bad38a04f425b61fdc085cdc85befd2b3a6af679cf2cf6,
  BRIDGE_SHA256 9525e51779eb74b2fd03bcdc920f4b890a1db2ca70d4cd444bbd57c28f073839.
  Only change vs ff28ba66 workflow: PATCH_SHA256 line.
- `ci-kit/ie-drag-paperdoll-clean.patch` = combined pristine->rev172
  patch (25 files, a3cd16bf56543b6230bad38a04f425b61fdc085cdc85befd2b3a6af679cf2cf6). Filename kept: workflow picks patch by this basename+pin.
  Byte-equal to engine/engine-patch/ie-exhaustive-api-successor.patch.
- `ci-kit/drag-bridge.lua` unchanged 9525e517. `ci-kit/INSTALL-PROOF.md`
  rev172. Root `.gitattributes`: *.patch -text, ci-kit/*.patch -text.
Submit ASAP: commit these at fork root (overwrite every other
ie-drag-paperdoll-clean.patch copy too), exact bytes via git push or
Contents API base64, never web-editor paste. Then Actions ->
openmw-ie-clean -> Run workflow (NEW run, never re-run old).
Log must show VERIFY-V4, EXACT_REV=yes, PIN-MATCH, APPLIED exact.
Artifact: openmw-ie-<run_id>-<attempt> (+ openmw-ie-logs-...).
Compile/Lua/Jack untested until CI + Jack proof. None activated.
