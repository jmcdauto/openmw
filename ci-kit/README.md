# CI31 kit conclusive-fix4 rev174 — HELD, compile-probe only
Do NOT submit without Jack go. No activation/install from this kit.
- `.github/workflows/openmw-ie.yml` workflow_dispatch only,
  OPENMW_REV f5641620fc052991563a42dc4b79923d0ebf1097,
  PATCH_SHA256 3f8500199c53e8bd68318e413cc54ae7a73dcb382422120bf357a91c47596622,
  BRIDGE_SHA256 9525e51779eb74b2fd03bcdc920f4b890a1db2ca70d4cd444bbd57c28f073839.
- `ci-kit/ie-drag-paperdoll-clean.patch` = combined pristine->rev174
  conclusive-fix4 patch (26 files, 3f8500199c53e8bd68318e413cc54ae7a73dcb382422120bf357a91c47596622).
  Filename kept: workflow picks patch by this basename+pin.
  Byte-equal to engine/engine-patch/ie-engine-conclusive.patch.
- `ci-kit/drag-bridge.lua` unchanged 9525e517.
  `ci-kit/INSTALL-PROOF.md` rev174 conclusive-fix.
  Root `.gitattributes`: *.patch -text, ci-kit/*.patch -text.
On Jack go only: commit these at fork root (overwrite every other
ie-drag-paperdoll-clean.patch copy too), exact bytes via git push or
Contents API base64, never web-editor paste. Then Actions ->
openmw-ie-clean -> Run workflow (NEW run, never re-run old).
Log must show VERIFY-V4, EXACT_REV=yes, PIN-MATCH, APPLIED exact.
Artifact: openmw-ie-<run_id>-<attempt> (+ openmw-ie-logs-...).
Compile/Lua/Jack untested until NEW CI + Jack proof. None activated.
