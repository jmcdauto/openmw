#!/usr/bin/env python3
"""Regression tests for IE barter defects 3-5 (session invalidation,
authoritative Offer result, borrow generation collision).

Stdlib-only. Performs static/structural checks on the patch text
(ci-kit/ie-drag-paperdoll-clean.patch) for the invariants that the fixes
establish. These checks prove the fix markers are present in the patch; they
do NOT prove the patched engine compiles or behaves correctly in-game -- that
remains the job of the CI build (openmw-ie-clean) and the manual in-game
verification steps printed at the end.

Usage:
    python3 ci-kit/test-barter-defects.py                 # check repo patch
    python3 ci-kit/test-barter-defects.py --patch FILE    # check a specific patch
    python3 ci-kit/test-barter-defects.py --tree DIR      # check a patched source tree

Exit code 0 = all invariants present, 1 = any invariant missing.
Run against the base (unfixed) patch to see a red demonstration.
"""

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PATCH = ROOT / "ci-kit" / "ie-drag-paperdoll-clean.patch"

checks = []  # (id, description, predicate(text)->bool)


def check(cid, desc, predicate):
    checks.append((cid, desc, predicate))


def section(text, start, end):
    """Return the text between two markers (inclusive), or '' if absent."""
    i = text.find(start)
    if i < 0:
        return ""
    j = text.find(end, i)
    if j < 0:
        return ""
    return text[i:j + len(end)]


# ---- Defect 3: barter session invalidation ----
check("D3-struct", "LuaInventoryClick carries mSessionId + mMerchant",
      lambda t: re.search(r"struct LuaInventoryClick[^}]*mSessionId[^}]*mMerchant", t, re.S)
      is not None)
check("D3-push-session", "both click push sites bind mSessionId = mLuaCaptureSessionId",
      lambda t: t.count("click.mSessionId = mLuaCaptureSessionId") >= 2)
check("D3-poll-session", "pollLuaInventoryClick drops stale session ids",
      lambda t: "click.mSessionId != mLuaCaptureSessionId" in t
      and "continue; // stale capture session" in t)
check("D3-poll-merchant", "poll validates merchant + window still open",
      lambda t: "trade->getPtr() == click.mMerchant" in t
      and "mGuiMode == GM_Container || mGuiMode == GM_Companion" in t)
check("D3-session-bumps", "mLuaCaptureSessionId bumped on context changes (>=4)",
      lambda t: t.count("++mLuaCaptureSessionId") >= 4)
check("D3-member", "mLuaCaptureSessionId member declared",
      lambda t: "std::uint64_t mLuaCaptureSessionId = 0;" in t)

# ---- Defect 4: authoritative Offer result ----
check("D4-struct", "TradeWindow::LuaOfferResult struct present",
      lambda t: "struct LuaOfferResult" in t
      and "int mGoldDelta = 0;    // signed gold actually transferred" in t)
check("D4-offerfn", "offerToMerchant() declared + defined",
      lambda t: "LuaOfferResult offerToMerchant();" in t
      and "TradeWindow::LuaOfferResult TradeWindow::offerToMerchant()" in t)
check("D4-submit-returns", "submitForLua() returns LuaOfferResult (not void)",
      lambda t: "LuaOfferResult submitForLua() { return offerToMerchant(); }" in t)
check("D4-authoritative", "barterSubmitForLua branches on offer.mOk / offer.mReason",
      lambda t: "const TradeWindow::LuaOfferResult offer = trade->submitForLua();" in t
      and "if (!offer.mOk)" in t
      and "r.mReason = offer.mReason.empty() ? \"offer-rejected\" : offer.mReason;" in t)
check("D4-no-heuristic", "before/after balance heuristic removed from submit",
      lambda t: "const int balanceBefore = trade->mCurrentBalance;" not in t
      and "borrowedBefore" not in section(t, "barterSubmitForLua", "catch (...)"))
check("D4-golddelta-struct", "LuaBorrowResult carries mGoldDelta",
      lambda t: "int mGoldDelta = 0; // authoritative gold outcome (barter submit)" in t)
check("D4-golddelta-queue", "QueuedState::Result carries mGoldDelta",
      lambda t: "int mGoldDelta = 0; // authoritative gold outcome (barter submit)" in t
      and "out.mGoldDelta = done.mGoldDelta;" in t)
check("D4-golddelta-callback", "callback table exposes goldDelta",
      lambda t: 'res["goldDelta"] = static_cast<double>(result.mGoldDelta);' in t)
check("D4-golddelta-result", "getRequestResult exposes goldDelta",
      lambda t: 'res["goldDelta"] = static_cast<double>(it->second.mGoldDelta);' in t)
# --- compile-guard: offer-function signature/brace sanity (C2447 class) ---
# The defect-4 extraction turned the old onOfferButtonClicked body into
# offerToMerchant() and added a wrapper. A botched extraction dropped the
# onAccept() signature, leaving its body as a dangling '{' (C2447). These
# checks catch that class of error locally.
def _offer_region(t):
    i = t.find("TradeWindow::LuaOfferResult TradeWindow::offerToMerchant()")
    if i < 0:
        return ""
    j = t.find("void TradeWindow::onCancelButtonClicked", i)
    return t[i:j] if j > 0 else t[i:i + 4000]

check("D4-onaccept-sig", "onAccept(MyGUI::EditBox*) signature restored",
      lambda t: "void TradeWindow::onAccept(MyGUI::EditBox* sender)" in t)
check("D4-no-dangling-brace",
      "no dangling '{' after onOfferButtonClicked wrapper (C2447 guard)",
      lambda t: "(void)offerToMerchant();\n    }\n    {\n        onOfferButtonClicked(sender);"
      not in t)
check("D4-offer-braces-balanced",
      "braces balanced in offerToMerchant..onAccept region",
      lambda t: _offer_region(t).count("{") == _offer_region(t).count("}")
      and _offer_region(t).count("{") > 0)
check("D4-onoffer-wrapper", "onOfferButtonClicked wrapper calls offerToMerchant",
      lambda t: "void TradeWindow::onOfferButtonClicked(MyGUI::Widget* /*sender*/)" in t
      and "(void)offerToMerchant();" in t)

# ---- Defect 5: borrow generation collision ----
check("D5-namespaced", "borrow generation namespaced by session id (high bits)",
      lambda t: "(static_cast<std::uint64_t>(mBarterSessionId) << 32)" in t
      and "(mLuaBorrowGeneration & 0xFFFFFFFFull) + 1" in t)
check("D5-no-reset-settrading", "mLuaBorrowGeneration NOT reset in setTrading",
      lambda t: "mLuaBorrowGeneration = 0" not in section(
          t, "void InventoryWindow::setTrading(bool trading)",
          "void InventoryWindow::setLuaInventoryCapture"))
check("D5-no-reset-clear", "mLuaBorrowGeneration NOT reset in window clear",
      lambda t: not re.search(r"mLuaBorrowed\.clear\(\);\s*mLuaBorrowGeneration = 0", t))
check("D5-check-remains", "generation staleness check retained",
      lambda t: "generation <= mLuaBorrowGeneration" in t)


def load_text(args):
    if args.tree:
        # Concatenate the touched source files from a patched source tree.
        tree = Path(args.tree)
        files = [
            "apps/openmw/mwgui/inventorywindow.cpp",
            "apps/openmw/mwgui/inventorywindow.hpp",
            "apps/openmw/mwgui/tradewindow.cpp",
            "apps/openmw/mwgui/tradewindow.hpp",
            "apps/openmw/mwlua/uibindings.cpp",
            "files/lua_api/openmw/ui.lua",
        ]
        parts = []
        for rel in files:
            p = tree / rel
            if p.is_file():
                parts.append(p.read_text(errors="replace"))
        return "\n".join(parts)
    # Patch mode: normalize to the RESULTING SOURCE so structural checks see
    # post-patch content, not diff markers. Removed lines ('-') are dropped
    # (they are not in the result); added ('+') and context (' ') lines have
    # their single leading marker stripped. This makes the dangling-brace
    # pattern in a broken patch visible to the checks.
    text = Path(args.patch).read_text(errors="replace")
    out = []
    for line in text.splitlines():
        if line.startswith("-"):
            continue  # removed line: not part of the resulting source
        if line.startswith("+"):
            out.append(line[1:])
        elif line.startswith(" "):
            out.append(line[1:])
        else:
            out.append(line)  # headers (@@, diff --git, etc.) kept as-is
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--patch", default=str(DEFAULT_PATCH))
    ap.add_argument("--tree", default=None,
                    help="check a patched source tree instead of the patch file")
    args = ap.parse_args()

    text = load_text(args)
    print(f"Checking: {args.tree if args.tree else args.patch}")
    print(f"{len(checks)} invariant checks\n")

    failures = 0
    for cid, desc, pred in checks:
        ok = pred(text)
        status = "PASS" if ok else "FAIL"
        if not ok:
            failures += 1
        print(f"[{status}] {cid}: {desc}")

    print()
    print("=" * 72)
    print("MANUAL IN-GAME VERIFICATION (not automated by this script):")
    print("  D3: open barter, queue an Alt-transfer/sell click, close the trade")
    print("      window, reopen with the SAME and a DIFFERENT merchant, poll the")
    print("      click -> must be dropped (empty), no item/gold moves to the new")
    print("      merchant. Container/companion: queue a transfer, close the")
    print("      window, reopen -> poll must be empty.")
    print("  D4: barter an offer the merchant REJECTS (haggle fail) and an offer")
    print("      with insufficient gold -> barterSubmit result must be ok=false")
    print("      with an authoritative reason; no session bump, no item/gold")
    print("      change. A successful offer returns ok=true with the real")
    print("      goldDelta. Branch on the returned result, not on a prediction.")
    print("  D5: in a barter session, borrow an item (note its generation), close")
    print("      and reopen barter, then present the stale borrow token -> must be")
    print("      rejected (stale-generation) with no borrow side effect; a fresh")
    print("      borrow in the new session must succeed with a new generation.")
    print("=" * 72)

    if failures:
        print(f"\nSUMMARY: FAIL ({failures}/{len(checks)} invariants missing)")
        return 1
    print(f"\nSUMMARY: PASS ({len(checks)}/{len(checks)} invariants present)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
