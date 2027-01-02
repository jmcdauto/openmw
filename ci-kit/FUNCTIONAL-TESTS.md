# Functional test checklist — IE drag / barter / pause parity

Manual, in-game checklist for the IE drag packet (pinned rev
`f5641620fc052991563a42dc4b79923d0ebf1097` + `ci-kit/ie-drag-paperdoll-clean.patch`).
Run every case against a freshly built artifact; record item counts (gold,
item quantity) **before and after** every count-sensitive case in the Notes
line. Any mismatch of ±1, duplication, vanishing item, crash, stranded icon,
or wrong gold/bounty = **FAIL**: stop, capture the exact row + log, do not retry.

## Setup

1. Build the pinned rev + patch (`.github/workflows/openmw-ie.yml`, job
   `openmw-ie-clean`, dispatched from the kit branch) — or the manual equivalent:
   checkout `f5641620fc052991563a42dc4b79923d0ebf1097` from `OpenMW/openmw`,
   apply `ci-kit/ie-drag-paperdoll-clean.patch`, build, deploy.
2. Verify the artifact identity before installing: `CI-ID.txt` must show
   `openmw_rev f5641620fc052991563a42dc4b79923d0ebf1097` and
   `patch_sha256 7832d18d0800ac44ca425e8a09ed46c1da70ef63f31d52d7de511b1984fe5a4c`.
   Mismatch = stop, report exact, do not install.
3. Use a **copied save** and isolated `--config` / `--user-data` inside the
   test folder. Never overwrite the primary install.
4. Pre-flight (automated): run `ci-kit/check-functional-packet.py` from the
   kit root; it must print `PASS` before any in-game case starts.

## Cases

### FT-01 — Inventory drag pick-up / drop
- **Steps:** Open inventory. Hold LMB on an item and drag; move it within the
  inventory and release.
- **Expected:** Item follows the cursor while dragged; on release it drops
  into the hovered slot (or returns to its origin slot). Item count unchanged.
- **Result:** [ ] PASS  [ ] FAIL — Notes (counts before/after): ____________

### FT-02 — Drop outside any window
- **Steps:** Start dragging an inventory item, move the cursor outside all
  windows, release.
- **Expected:** Drag cancels; item returns to its origin slot. No count change,
  no stranded icon.
- **Result:** [ ] PASS  [ ] FAIL — Notes: ____________

### FT-03 — Drag swap
- **Steps:** Drag one inventory item onto a different occupied inventory slot
  and release.
- **Expected:** The two items exchange slots. Counts unchanged.
- **Result:** [ ] PASS  [ ] FAIL — Notes: ____________

### FT-04 — Stack split / merge
- **Steps:** Drag one item onto a stack of the same item (merge); then drag
  part of a stack into an empty slot (split).
- **Expected:** Merge sums quantities; split divides correctly. Quantities
  exact before/after.
- **Result:** [ ] PASS  [ ] FAIL — Notes: ____________

### FT-05 — Drag to paperdoll (equip)
- **Steps:** Drag a wearable item from inventory onto the matching paperdoll
  slot (weapon/armor/shield).
- **Expected:** Item equips immediately; character model updates; inventory
  count decremented by exactly 1.
- **Result:** [ ] PASS  [ ] FAIL — Notes: ____________

### FT-06 — Drag from paperdoll (unequip)
- **Steps:** Drag an equipped item off the paperdoll into an inventory slot.
- **Expected:** Item unequips, appears in inventory; count incremented by 1.
- **Result:** [ ] PASS  [ ] FAIL — Notes: ____________

### FT-07 — Container take / put
- **Steps:** Open a container. Drag an item out (take); drag an inventory
  item into the container (put).
- **Expected:** Ownership and counts correct on both sides; weight/encumbrance
  updates. No duplication.
- **Result:** [ ] PASS  [ ] FAIL — Notes: ____________

### FT-08 — Companion transfer
- **Steps:** Open the companion window. Transfer an item to the companion
  (Alt+click and/or drag, per the vanilla interaction used).
- **Expected:** Item moves to companion inventory; source count decremented
  exactly; no duplication.
- **Result:** [ ] PASS  [ ] FAIL — Notes: ____________

### FT-09 — Barter buy / sell
- **Steps:** Open the trade window with a merchant. Buy an item; sell an item.
- **Expected:** Gold decreases by the buy price, increases by the sell price;
  item quantities exact; merchant stock behaves normally.
- **Result:** [ ] PASS  [ ] FAIL — Notes (gold before/after): ____________

### FT-10 — Barter Alt-transfer and quantity / gold handling
- **Steps:** In the trade window, Alt+click an item to transfer it (Alt-transfer),
  adjust the quantity slider, and complete a multi-item buy/sell.
- **Expected:** Alt-transfer moves the item through the queued vanilla click
  path without borrowing/dropping in the engine; quantities and gold are exact
  after every operation; no duplicated or lost items.
- **Result:** [ ] PASS  [ ] FAIL — Notes: ____________

### FT-11 — Drag cancel (Esc / right-click)
- **Steps:** Start dragging an item; cancel once with Esc and once with a
  right-click.
- **Expected:** Drag cancels immediately both ways; item returns to origin;
  counts unchanged.
- **Result:** [ ] PASS  [ ] FAIL — Notes: ____________

### FT-12 — Drag while paused / pause during drag
- **Steps:** (a) Pause the game, then start and complete a drag in the pause
  menu/inventory. (b) Start a drag, then pause mid-drag, then finish/cancel.
- **Expected:** Behaviour matches vanilla pause behaviour; the drag either
  completes exactly once or cancels cleanly; no count change, no duplication,
  no lost item.
- **Result:** [ ] PASS  [ ] FAIL — Notes: ____________

### FT-13 — Window close during drag
- **Steps:** Start dragging an item, then close the window (Esc or window
  close) while the item is still held.
- **Expected:** Drag is cancelled cleanly; item returns to its source; counts
  unchanged; window closes normally.
- **Result:** [ ] PASS  [ ] FAIL — Notes: ____________

### FT-14 — Cursor visibility (_showMouseCursor)
- **Steps:** Observe cursor visibility while opening/closing inventory,
  dragging, and in the pause menu. The private `_showMouseCursor` binding is
  intentionally **not** exposed; cursor control is via the public
  `setCursorVisible` API.
- **Expected:** Cursor appears/disappears correctly in all states; no missing
  cursor while dragging; no reliance on the unbound private hook.
- **Result:** [ ] PASS  [ ] FAIL — Notes: ____________

### FT-15 — Duplication sweep (closing check)
- **Steps:** Re-run FT-01…FT-13 with counts recorded before/after each case.
  Re-check gold, bounty, and every touched item quantity against the
  pre-test log.
- **Expected:** Zero ±1 mismatches, zero duplication, zero vanishing items,
  zero crashes across the whole run.
- **Result:** [ ] PASS  [ ] FAIL — Notes: ____________

## Reporting a failure

Stop at the first FAIL. Record: case number, exact step reached, item/gold
counts before and after, the exact artifact identity (`CI-ID.txt`), and any
log lines. Do not retry the case on the same build — re-dispatch a fresh CI
run if the build itself is suspect.
