# CI kit exhaustive API successor rev173 (exact, fork root layout)
- `.github/workflows/openmw-ie.yml` workflow_dispatch only,
  OPENMW_REV f5641620fc052991563a42dc4b79923d0ebf1097,
  PATCH_SHA256 7832d18d0800ac44ca425e8a09ed46c1da70ef63f31d52d7de511b1984fe5a4c,
  BRIDGE_SHA256 9525e51779eb74b2fd03bcdc920f4b890a1db2ca70d4cd444bbd57c28f073839.
  Only change vs ff28ba66 workflow: PATCH_SHA256 line.
- `ci-kit/ie-drag-paperdoll-clean.patch` = combined pristine->rev173
  patch (25 files, 7832d18d0800ac44ca425e8a09ed46c1da70ef63f31d52d7de511b1984fe5a4c). Filename kept: workflow picks patch by this basename+pin.
  Same as engine/engine-patch/ie-exhaustive-api-successor.patch except a
  comment-only TODO resolution in apps/openmw/mwlua/uibindings.cpp (patch
  line ~5002); see ci-kit/DRAG-BRIDGE-GAPS.md.
- `ci-kit/drag-bridge.lua` unchanged 9525e517. `ci-kit/INSTALL-PROOF.md`
  rev173. Root `.gitattributes`: *.patch -text, ci-kit/*.patch -text.
Submit ASAP: commit these at fork root (overwrite every other
ie-drag-paperdoll-clean.patch copy too), exact bytes via git push or
Contents API base64, never web-editor paste. Then Actions ->
openmw-ie-clean -> Run workflow (NEW run, never re-run old).
Log must show VERIFY-V4, EXACT_REV=yes, PIN-MATCH, APPLIED exact.
Artifact: openmw-ie-<run_id>-<attempt> (+ openmw-ie-logs-...).
CI #26 run53048135404 FAILED compile rev172 worldbindings.cpp(353) auto* from Misc::NotNullPtr<MWBase::World>; rev173 fixes exact type, 3-line patch delta. Compile/Lua/Jack untested until NEW CI + Jack proof. None activated.
