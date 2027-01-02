# CI kit exhaustive API successor rev173 (exact, fork root layout)
- `.github/workflows/openmw-ie.yml` workflow_dispatch only,
  OPENMW_REV f5641620fc052991563a42dc4b79923d0ebf1097,
  PATCH_SHA256 f5e47ee8ef4ead59afb09c249c54298c3832fd33ffc135c21f0f965c178eebb6
  (current source hash; `.github/workflows/openmw-ie.yml` still has the prior pin,
  so dispatch is blocked until that workflow pin is synchronized),
  BRIDGE_SHA256 9525e51779eb74b2fd03bcdc920f4b890a1db2ca70d4cd444bbd57c28f073839.
  Only change vs ff28ba66 workflow: PATCH_SHA256 line.
- `ci-kit/ie-drag-paperdoll-clean.patch` = combined pristine->rev173 patch
  and the source of truth. Filename kept: workflow picks patch by this basename
  and its SHA pin, which must match before dispatch.
- `ci-kit/drag-bridge.lua` unchanged 9525e517. `ci-kit/INSTALL-PROOF.md`
  rev173. Root `.gitattributes`: *.patch -text, ci-kit/*.patch -text.
Submit ASAP: commit these at fork root (overwrite every other
ie-drag-paperdoll-clean.patch copy too), exact bytes via git push or
Contents API base64, never web-editor paste. Then Actions ->
openmw-ie-clean -> Run workflow (NEW run, never re-run old).
Log must show VERIFY-V4, EXACT_REV=yes, PIN-MATCH, APPLIED exact.
Artifact: openmw-ie-<run_id>-<attempt> (+ openmw-ie-logs-...).
CI #26 run53048135404 FAILED compile rev172 worldbindings.cpp(353) auto* from Misc::NotNullPtr<MWBase::World>; rev173 fixes exact type, 3-line patch delta. Compile/Lua/Jack untested until NEW CI + Jack proof. None activated.

## Patch contract tests

Run `python3 -m unittest discover -s ci-kit/tests -v` for the source-level
drag-generation and click-queue contract tests. To verify patch applicability,
check out the pinned `OPENMW_REV` in a temporary/test checkout and run
`git apply --check /path/to/ci-kit/ie-drag-paperdoll-clean.patch` there; do not
apply the patch to this repository's main tree.
