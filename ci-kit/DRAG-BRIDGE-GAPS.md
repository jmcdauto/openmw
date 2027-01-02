# Drag-bridge gaps and proposed fixes

Documents known gaps and parity risks in the IE drag packet
(`ci-kit/ie-drag-paperdoll-clean.patch`, `ci-kit/ie-drag-api-f5641620fc.patch`,
`ci-kit/drag-bridge.lua`). **Proposals only** — nothing here is implemented in
this packet; engine changes require a separate, reviewed patch against the
pinned rev.

## 1. `claim` disabled — Lua-transfer duplication risk

- **Current behaviour:** `M.claim()` in `ci-kit/drag-bridge.lua` always returns
  `{ok=false, reason='claim-disabled'}`; `transferFn` is never called. The
  engine cannot verify that a Lua-side transfer *moved* the item rather than
  *copied* it.
- **Evidence:** `ci-kit/drag-bridge.lua` (`function M.claim`), and the
  `completeDrag` path in `apps/openmw/mwgui/draganddrop.cpp` (drag bridge
  additions in `ci-kit/ie-drag-paperdoll-clean.patch`).
- **User-visible risk:** If a mod were allowed to claim-transfer the dragged
  item, a naive Lua implementation could duplicate the item instead of moving
  it — items appear twice, breaking inventory counts and economy.
- **Proposed fix (engine, smallest safe step):** Keep `claim` disabled. If a
  verified Lua transfer is ever required, add an engine-side verified move:
  the engine performs the item transfer itself and reports the exact resulting
  count, so a Lua "transfer" is a request the engine executes and checks, not
  a bare callback. Lua fallback for now: always complete via an engine target
  (`completeDrag` with a target) and never claim-transfer.
- **Verify:** Functional case FT-15 (duplication sweep) and FT-10
  (Alt-transfer); item counts before/after must be exact.

## 2. `worldDrop` unsupported — no engine world drop target

- **Current behaviour:** `M.worldDrop()` returns
  `{ok=false, reason='world-drop-unsupported'}`. There is no engine drop target
  for releasing a dragged item into the world.
- **Evidence:** `ci-kit/drag-bridge.lua` (`function M.worldDrop`), comment in
  the same file ("World-drop is a known IE gap until an engine drop target
  exists").
- **User-visible risk:** A Lua drag cannot place an item on the ground in the
  world; mods that expect world-drop (drop-to-ground mechanics) silently fail
  with a clear error, and IE-native drop-to-world behaviour is not reachable
  through the bridge.
- **Proposed fix (engine, smallest safe step):** Implement a world drop target
  in `MWGui::DragAndDrop` (release over terrain → raycast → world drop with
  proper ownership/stack handling) and expose it through the bridge; a purely
  Lua workaround is not possible because the drop must interact with the
  world/physics layer.
- **Verify:** New manual case — drag an item, release over terrain; the item
  should appear in the world with the correct count, and a pickup sweep should
  show no duplication.

## 3. Character-preview resource requires per-frame refresh

- **Current behaviour:** `M.preview()` returns `{ok,width,height,uvRight,...,
  resource,texture}`; the returned resource must be refreshed **every frame**
  while the doll is displayed (and after equipment changes). There is no
  dedicated Lua RTT refresh hook.
- **Evidence:** `ci-kit/drag-bridge.lua` (`function M.preview`, comment
  "refresh PER FRAME while the doll is displayed"), `components/lua_ui/image.cpp`
  and `components/lua_ui/resources.hpp` changes in
  `ci-kit/ie-drag-paperdoll-clean.patch`.
- **User-visible risk:** If the mod fails to refresh every frame (or after an
  equipment change), the paperdoll shows a stale frame — wrong/blank
  equipment display, or a preview that does not match the current character.
- **Proposed fix (engine, smallest safe step):** Keep the per-frame Lua refresh
  as the working mechanism, and additionally have the engine emit a
  preview-invalidated signal on equipment change so a Lua mod can refresh on
  change instead of polling every frame; alternatively expose a
  `refreshCharacterPreview()` binding. This reduces stale frames without
  changing current behaviour.
- **Verify:** Functional case FT-05/FT-06: after equipping/unequipping, the
  preview must update without closing/reopening the window, and no stale frame
  persists.

## 4. Lua-queued Alt-transfer for barter / container / companion (no engine borrow/drop)

- **Current behaviour:** Vanilla Alt-click transfers are not performed by the
  engine. Instead, vanilla inventory clicks are captured
  (`setVanillaInventoryCapture`) and queued; the Lua side polls them
  (`pollVanillaInventoryClick`) and performs the transfer through the vanilla
  API. The engine never borrows or drops items for this path.
- **Evidence:** `files/lua_api/openmw/ui.lua` and
  `apps/openmw/mwlua/uibindings.cpp` additions in
  `ci-kit/ie-drag-paperdoll-clean.patch`; `ci-kit/README.md` describes the
  vanilla-inventory capture queue.
- **User-visible risk:** Parity gap versus IE-native Alt-transfer: correctness
  depends on capture/poll timing (a click outside the capture window can be
  missed or mis-queued), and quantity/gold handling is performed in Lua, so a
  mismatch can produce wrong counts or a dropped transfer. Counts must be
  verified after every operation.
- **Proposed fix (engine, smallest safe step):** Keep the queued path working,
  but harden it: report exact per-click results (item, count, success reason)
  from the capture queue, and add count verification on both sides; a longer
  term engine-native Alt-transfer in the trade/container/companion windows
  would remove the timing dependency entirely.
- **Verify:** Functional cases FT-07, FT-08, FT-10 (Alt-transfer, quantity,
  gold); counts before/after each operation must be exact (FT-15 sweep).

## 5. Untouched engine surfaces — parity exposure

- **Current behaviour:** The patches modify only the GUI/window-manager,
  drag-and-drop, item-model, Lua UI/world binding and Lua UI image layers.
  The following surfaces are **not** modified: `mwinput` (input handling),
  `mwmechanics` (barter math, pickpocket, crime), `mwworld` (item ownership,
  world persistence), `mwrender` (rendering).
- **Evidence:** Patch file lists in `ci-kit/ie-drag-paperdoll-clean.patch`
  and `ci-kit/ie-drag-api-f5641620fc.patch` (no files under
  `apps/openmw/mwinput`, `apps/openmw/mwmechanics`, `apps/openmw/mwworld`,
  `apps/openmw/mwrender`).
- **User-visible risk:** Drag is implemented at the GUI layer, so
  input-layer behaviours (hotkeys during a drag, controller input) may differ
  from IE; barter/crime/pickpocket logic remains upstream OpenMW, so IE
  parity for those flows depends on the Lua layer. A future upstream change
  to any untouched surface is not covered by this patch.
- **Proposed fix (engine, smallest safe step):** Do not patch speculatively.
  Instead, audit each surface against IE behaviour using the functional
  checklist and only add targeted, minimal patches where a parity issue is
  actually observed; keep each such change on its own reviewable patch.
- **Verify:** Functional cases FT-01…FT-15, plus focused input checks (keys
  during drag, controller cycle) noted in the tester's notes.

## Resolved in this packet

- **TODO marker in `uibindings.cpp`:** the patch context at
  `apps/openmw/mwlua/uibindings.cpp` (patch line ~5002, hunk
  `@@ -473,6 +1046,2178 @@`) contained upstream's leftover
  `// TODO` + commented-out `// api["_showMouseCursor"] = [](bool) {};`
  (a never-implemented private binding). This packet resolves it with a
  comment-only replacement (the two context lines became a `-`/`+` pair,
  hunk line counts unchanged, zero behaviour change). Verified: the edited
  patch applies cleanly to pinned rev `f5641620fc052991563a42dc4b79923d0ebf1097`
  (`git apply --check`), and a differential apply against the baseline patch
  shows only those two comment lines differ in the patched tree.
  `PATCH_SHA256` in `.github/workflows/openmw-ie.yml` (and the hash references
  in `ci-kit/README.md`) updated to
  `7832d18d0800ac44ca425e8a09ed46c1da70ef63f31d52d7de511b1984fe5a4c`.
