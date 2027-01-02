# CI31 kit superset stale-click rev175 — HELD, compile-probe only
Do NOT submit without Jack go. No activation/install from this kit.

## Stage 0 — single canonical version manifest + fail-closed parity

`ci-kit/VERSION.json` is the **single source of truth** for the kit version:
the canonical paperdoll patch (path + SHA256), the bridge, the pinned
`OPENMW_REV`, and the workflow/README pins, plus the current per-line patch
SHA256 for `master` and `ie-drag-ci`. There is exactly **one** patch surface
in the kit: `ci-kit/ie-drag-paperdoll-clean.patch`. Any other `*.patch`
anywhere in the repo is a FAIL.

**Canonical line: rev175 superset.** The canonical paperdoll patch is the
rev175 superset stale-click patch `287a653c…` (combines PR #3 capture-token
authorisation + PR #2 session-validity into one unified drop-precedence
surface; conclusive layer rev174 preserved byte-identical). `master` rev174
and `ie-drag-ci` rev173 must adopt it to reach parity.

Run the fail-closed checker (stdlib-only, no new dependencies):

    python3 ci-kit/check-stage0.py                 # full mode (cross-branch parity)
    python3 ci-kit/check-stage0.py --local-only    # local checks; parity NOT verified

**Fail-closed** means every check is PASS or FAIL — no outcome is left
unchecked. Any missing file, malformed field, hash mismatch, stale README
hash, competing patch, or unavailable git ref is a FAIL, and the script exits
non-zero on any FAIL. `--local-only` verifies local files, hashes, workflow
pins and README against VERSION.json. It does NOT run the cross-branch parity
comparison; parity is NOT verified in this mode (it prints that parity was not
verified), so the PR branch itself can be green
locally while full mode honestly reports current divergence.

**Current parity status:** `singlePatchParity = false`. As of this commit,
the canonical rev175 superset is `287a653c…` (this branch); `master` (rev174)
still carries paperdoll patch `3f850019…` (does NOT match) while `ie-drag-ci`
(rev173) carries `104c9ccf…` (does NOT match). The lines **diverge** from the
new canonical. This packet records that honestly and does NOT overwrite either
line to force parity; full-mode checker is expected to FAIL on both until
they adopt the canonical rev175 patch. `--local-only` is green (local files
agree with this manifest).

### Deferred (explicit)

Each deferred item is a named tuple of (item, current state, what unblocks
it, owner/next step):

1. **master rev174 -> rev175 superset adoption** — current state: master
   rev174 carries paperdoll patch `3f850019…`; canonical is now rev175
   superset `287a653c…`; parity = false. Unblocks when: master adopts the
   canonical rev175 patch (byte-identical to `287a653c…`). Owner/next step:
   next packet / Pliebus.
2. **ie-drag-ci rev173 parity adoption** — current state: ie-drag-ci rev173
   carries paperdoll patch `104c9ccf…`; canonical is rev175 superset
   `287a653c…`; parity = false. Unblocks when: ie-drag-ci adopts the
   canonical rev175 patch (byte-identical to `287a653c…`). Owner/next step:
   next packet / Pliebus.
3. **full-mode parity check in CI** — current state: the `stage0-check`
   workflow gates only on `--local-only`; full-mode parity is not run in CI.
   Unblocks when: parity becomes true (master and ie-drag-ci adopt the
   canonical rev175 patch). Owner/next step: Pliebus / next packet.
4. **required status check** — current state: the `stage0-check` workflow's
   `check` job is advisory only until it is set as a required status check in
   master branch protection. Unblocks when: branch protection for master sets
   the `check` job (stage0-check workflow) as a required status check.
   Owner/next step: repository admin / Pliebus (cannot be done from within
   the PR).

No other deferrals are implied in VERSION.json, README, the checker, or the
PR body beyond the three listed above.

### Required status check note

The `stage0-check` workflow's **`check`** job must be set as a **required
status check** in branch protection for `master` (exact check name as it
appears on the PR: `check`). This cannot be done from within PR #4 itself.
Until it is set, the checker is **advisory only** — it runs and reports, but
does not block merges. Do not attempt to change branch protection settings
from within the PR.

- `.github/workflows/openmw-ie.yml` workflow_dispatch only,
  OPENMW_REV f5641620fc052991563a42dc4b79923d0ebf1097,
  PATCH_SHA256 b869d7b9151fccbdcffe337a472d196b492d46f5ea16a5db3daa008aaf240cff,
  BRIDGE_SHA256 9525e51779eb74b2fd03bcdc920f4b890a1db2ca70d4cd444bbd57c28f073839.
- `ci-kit/ie-drag-paperdoll-clean.patch` = combined pristine->rev175
  superset stale-click patch (27 files, b869d7b9151fccbdcffe337a472d196b492d46f5ea16a5db3daa008aaf240cff).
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
