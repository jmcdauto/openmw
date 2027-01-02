# CI31 rev174 + PR #3 defects 1–2 — NO-MERGE compile probe
Held pending the stale-click superset decision. No activation/install from this kit.

## Stage 0 — single canonical version manifest + fail-closed parity

`ci-kit/VERSION.json` is the **single source of truth** for the kit version:
the canonical paperdoll patch (path + SHA256), the bridge, the pinned
`OPENMW_REV`, and the workflow/README pins, plus the current per-line patch
SHA256 for `master` and `ie-drag-ci`. There is exactly **one** patch surface
in the kit: `ci-kit/ie-drag-paperdoll-clean.patch`. Any other `*.patch`
anywhere in the repo is a FAIL.
The checker hashes the patch and bridge after CRLF-to-LF normalization, so
Windows checkout line endings do not alter their manifest hashes; content
changes still fail the hash checks.

**Pinned source line: master rev174.** This proof-branch patch preserves the
rev174 conclusive layer and API, then overlays only PR #3 defects 1–2. Its
candidate SHA256 is `b08025556f1dd78909b4cd7a3d499739aaf6d9d12b08885e18513da9a342e115`.
Master still carries its prior rev174 patch (`3f850019…`); ie-drag-ci rev173
carries `104c9ccf…`.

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

**Current parity status:** `singlePatchParity = false`. The proof-branch
candidate (`b0802555…`) differs from both master rev174 (`3f850019…`) and
ie-drag-ci rev173 (`104c9ccf…`). This packet records that honestly, does NOT
overwrite either line to force parity, and makes no cross-branch parity claim.
Full-mode parity remains deferred; local-only checks do not verify it.

### Deferred (explicit)

Each deferred item is a named tuple of (item, current state, what unblocks
it, owner/next step):

1. **ie-drag-ci rev173 parity adoption** — current state: ie-drag-ci rev173
   carries paperdoll patch `104c9ccf…`, master rev174 carries `3f850019…`,
   and this proof branch carries candidate `b0802555…`; parity = false.
   Unblocks when: the canonical candidate is adopted consistently on both
   lines. Owner/next step: next packet / Pliebus.
2. **full-mode parity check in CI** — current state: the `stage0-check`
   workflow gates only on `--local-only`; full-mode parity is not run in CI.
   Unblocks when: parity becomes true after both branches adopt the canonical
   candidate. Owner/next step: Pliebus / next packet.
3. **required status check** — current state: the `stage0-check` workflow's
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
  PATCH_SHA256 b08025556f1dd78909b4cd7a3d499739aaf6d9d12b08885e18513da9a342e115,
  BRIDGE_SHA256 9525e51779eb74b2fd03bcdc920f4b890a1db2ca70d4cd444bbd57c28f073839.
- `ci-kit/ie-drag-paperdoll-clean.patch` = rev174 conclusive-fix4 patch with
  only PR #3 defect 1–2 hunks overlaid (26 files,
  b08025556f1dd78909b4cd7a3d499739aaf6d9d12b08885e18513da9a342e115).
  The rev174 conclusive header/API and revision 174 remain intact. Filename
  kept: workflow picks patch by this basename+pin; this proof candidate is
  intentionally not byte-equal to the master patch.
- `ci-kit/drag-bridge.lua` unchanged 9525e517.
  `ci-kit/INSTALL-PROOF.md` contains legacy install instructions and does not
  apply to this candidate.
  Root `.gitattributes`: *.patch -text, ci-kit/*.patch -text.

The existing `openmw-ie-clean` workflow is workflow-dispatch only. After this
proof branch is pushed, a new run can be dispatched from Actions to compile
the candidate patch against the pinned revision. It must log VERIFY-V4,
EXACT_REV=yes, PIN-MATCH, and APPLIED exact. This is compile evidence only;
the candidate is not installed or activated. No compile or runtime proof has
been run yet.

### Patch contract tests

Run `python3 -m unittest discover -s ci-kit/tests -v` for the source-level
drag-generation and click-queue contract tests. To verify patch applicability,
check out the pinned `OPENMW_REV` in a temporary/test checkout and run
`git apply --check /path/to/ci-kit/ie-drag-paperdoll-clean.patch` there; do not
apply the patch to this repository's main tree.

### Click capture and drag-generation capabilities

Click capture has one active owner across direct polling and `pollEvents`.
Registration succeeds only when unowned and returns an opaque, monotonically
unique numeric token. Every direct poll requires that token; release requires
the matching owner and token. Wrong or stale tokens cannot poll, release, or
inherit another owner's queue. Mode, container/companion/merchant target,
trading-state changes, and capture release invalidate the token and clear the
queue.

Clicks expire after 250 ms; the queue is capped at 32 entries and rejects new
clicks on overflow. The current owner receives `overflow=true` on the next
valid direct poll, or `UiItemClickOverflow` from `pollEvents`. Overflow state
is cleared on delivery or invalidation and is never transferred to a later
owner.

`getLuaDragInfo()` never returns a generation. A Lua-started drag's generation
is returned only to its starter; a vanilla-started generation is available
only to the current capture-token holder. Vanilla drag validation and
completion also require that token. Failed `startDrag` calls do not expose a
live generation.
