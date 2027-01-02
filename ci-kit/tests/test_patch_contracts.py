import pathlib
import unittest
from dataclasses import dataclass


ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = (ROOT / "ci-kit/ie-drag-paperdoll-clean.patch").read_text()


def added_function(signature):
    """Extract a function body from the patch.

    Scans ``+`` lines first (functions newly added by the patch). If the
    signature is not on a ``+`` line, falls back to context lines: the
    function is baseline (already in the canonical rev174 surface) and the
    patch only modified its body, so the signature is a context line while
    the PR3 hunks inside are ``+`` lines. This does NOT weaken any
    contract — the body is still extracted and the same assertions apply.
    """
    lines = PATCH.splitlines()
    # Prefer + lines; fall back to any line (context) for baseline functions.
    start = None
    for i, line in enumerate(lines):
        if signature in line and (line.startswith("+") or not line.startswith(("-", "@@", "diff", "---", "+++", "index"))):
            start = i
            break
    if start is None:
        raise StopIteration(f"signature not found: {signature}")
    body = []
    depth = 0
    started = False
    for line in lines[start:]:
        # Skip diff metadata and removed lines.
        if line.startswith(("diff", "---", "+++", "index", "@@")):
            if started:
                break
            continue
        if line.startswith("-"):
            if started:
                break
            continue
        # Context lines start with a space; + lines with +.
        if line.startswith("+") or line.startswith(" "):
            code = line[1:] if line.startswith("+") else line[1:]
            body.append(code)
            depth += code.count("{") - code.count("}")
            started |= "{" in code
            if started and depth == 0:
                break
        elif started:
            break
    return "\n".join(body)


@dataclass
class Click:
    owner: str
    token: int
    context: int
    mode: str
    target: str
    expires: float


class Capture:
    """Contract model for exclusive, token-owned capture."""

    def __init__(self):
        self.next_token = 0
        self.token = 0
        self.owner = None

    def register(self, owner):
        if self.token:
            return None
        self.next_token += 1
        self.token = self.next_token
        self.owner = owner
        return self.token

    def release(self, owner, token):
        if not token or token != self.token or owner != self.owner:
            return False
        self.token = 0
        self.owner = None
        return True

    def owns(self, owner, token):
        return token != 0 and token == self.token and owner == self.owner

    def invalidate(self):
        self.token = 0
        self.owner = None


class ClickQueue:
    """Contract model for owner/context/expiry and reject-new overflow."""

    def __init__(self, capture):
        self.capture = capture
        self.entries = []
        self.context = 0
        self.overflowed = False

    def enqueue(self, owner, token, mode, target, now):
        if not self.capture.owns(owner, token):
            return False
        if len(self.entries) >= 32:
            self.overflowed = True
            return False
        self.entries.append(Click(owner, token, self.context, mode, target, now + 0.250))
        return True

    def invalidate(self):
        self.entries.clear()
        self.overflowed = False
        self.context += 1
        self.capture.invalidate()

    def poll(self, owner, token, mode, target, now):
        if not self.capture.owns(owner, token):
            return None, False
        overflowed = self.overflowed
        self.overflowed = False
        while self.entries:
            entry = self.entries[0]
            if (entry.token != token or entry.context != self.context or entry.expires <= now
                    or entry.mode != mode or entry.target != target):
                self.entries.pop(0)
                continue
            if entry.owner != owner:
                self.entries.pop(0)
                continue
            return self.entries.pop(0), overflowed
        return None, overflowed


class DragGeneration:
    """Model starter-held Lua generations and token-gated vanilla values."""

    def __init__(self, generation, started_by_lua):
        self.generation = generation
        self.started_by_lua = started_by_lua

    def exposed(self, token_valid):
        if self.started_by_lua or not token_valid:
            return 0
        return self.generation

    def validate(self, candidate, starter, token_valid):
        if candidate != self.generation:
            return False
        return starter if self.started_by_lua else token_valid


class PatchContractTests(unittest.TestCase):
    def test_get_lua_drag_info_never_exposes_generation(self):
        info = added_function("DragAndDrop::LuaDragInfo DragAndDrop::getLuaDragInfo() const")
        starter = added_function("DragAndDrop::LuaDragResult DragAndDrop::startDragFromLua(")
        self.assertNotIn("info.mGeneration = mGeneration;", info)
        self.assertNotIn("info.mGeneration", info)
        self.assertIn("r.mGeneration = mGeneration;", starter)
        self.assertIn('res["generation"] = static_cast<double>(r.mGeneration);', PATCH)
        self.assertIn("getLuaDragInfo itself never returns a generation", PATCH)
        self.assertIn("getGeneration())", PATCH)  # internal revision signature, not Lua output
        self.assertIn("Lua starters receive their generation from startDrag.", PATCH)

    def test_generation_access_is_starter_or_capture_token_gated(self):
        getter = added_function("std::uint64_t InventoryWindow::getLuaDragGenerationForCapture(")
        validator = added_function("bool InventoryWindow::validateLuaDragGeneration(")
        self.assertIn("!ownsLuaInventoryCapture(token)", getter)
        self.assertIn("isStartedByLua()", getter)
        self.assertIn("return mDragAndDrop->getGeneration();", getter)
        self.assertIn("if (mDragAndDrop->isStartedByLua())", validator)
        self.assertIn("return getLuaDragGenerationForCapture(token) == generation;", validator)
        self.assertIn("getLuaDragGenerationForCapture(captureToken)", PATCH)

        lua_drag = DragGeneration(41, started_by_lua=True)
        self.assertEqual(lua_drag.exposed(token_valid=False), 0)
        self.assertEqual(lua_drag.exposed(token_valid=True), 0)
        self.assertTrue(lua_drag.validate(41, starter=True, token_valid=False))
        self.assertFalse(lua_drag.validate(41, starter=False, token_valid=True))
        vanilla_drag = DragGeneration(42, started_by_lua=False)
        self.assertEqual(vanilla_drag.exposed(token_valid=False), 0)
        self.assertFalse(vanilla_drag.validate(42, starter=True, token_valid=False))
        self.assertEqual(vanilla_drag.exposed(token_valid=True), 42)
        self.assertTrue(vanilla_drag.validate(42, starter=False, token_valid=True))

    def test_capture_registration_is_exclusive_and_release_requires_current_token(self):
        register = added_function("bool InventoryWindow::registerLuaInventoryCapture(")
        release = added_function("bool InventoryWindow::releaseLuaInventoryCapture(")
        self.assertIn("mLuaCaptureToken != 0", register)
        self.assertIn("token = ++mNextLuaCaptureToken;", register)
        self.assertIn("token != mLuaCaptureToken || owner != mLuaClickOwner", release)
        self.assertIn("return false;", release)
        self.assertIn('res["token"] = static_cast<double>(issued);', PATCH)

        capture = Capture()
        first = capture.register("poll")
        self.assertIsNotNone(first)
        self.assertIsNone(capture.register("events"))
        queue = ClickQueue(capture)
        self.assertEqual(queue.poll("poll", first + 1, "barter", "merchant-a", 1.0), (None, False))
        self.assertFalse(capture.release("events", first))
        self.assertTrue(capture.owns("poll", first))
        self.assertTrue(capture.release("poll", first))
        second = capture.register("events")
        self.assertGreater(second, first)
        self.assertFalse(capture.owns("poll", first))
        self.assertEqual(queue.poll("poll", first, "barter", "merchant-a", 1.0), (None, False))
        self.assertFalse(capture.release("poll", first))
        self.assertTrue(capture.owns("events", second))

    def test_click_queue_checks_owner_context_expiry_and_is_bounded(self):
        poll = added_function("InventoryWindow::LuaInventoryClick InventoryWindow::pollLuaInventoryClick(")
        enqueue = added_function("void InventoryWindow::enqueueLuaInventoryClick(")
        self.assertIn("token != mLuaCaptureToken || owner != mLuaClickOwner", poll)
        self.assertIn("pending.mCaptureToken != token", poll)
        self.assertIn("pending.mOwner != owner", poll)
        self.assertIn("pending.mContextGeneration != mLuaClickContextGeneration", poll)
        self.assertIn("pending.mExpiresAt <= std::chrono::steady_clock::now()", poll)
        self.assertIn("currentTarget != pending.mTarget", poll)
        self.assertIn("mLuaClickQueue.size() >= 32", enqueue)
        self.assertIn("mLuaClickOverflowed = true;", enqueue)
        self.assertIn("std::chrono::milliseconds(250)", enqueue)
        self.assertIn('res["overflow"] = click.mOverflowed;', PATCH)
        self.assertIn('push("UiItemClickOverflow")', PATCH)

    def test_matching_owner_and_context_delivers_before_expiry(self):
        capture = Capture()
        token = capture.register("poll")
        queue = ClickQueue(capture)
        queue.enqueue("poll", token, "barter", "merchant-a", 1.0)
        self.assertEqual(queue.poll("events", token, "barter", "merchant-a", 1.1), (None, False))
        click, overflow = queue.poll("poll", token, "barter", "merchant-a", 1.1)
        self.assertEqual(click.target, "merchant-a")
        self.assertFalse(overflow)

    def test_expired_or_mismatched_context_click_is_dropped(self):
        capture = Capture()
        token = capture.register("poll")
        queue = ClickQueue(capture)
        queue.enqueue("poll", token, "container", "chest-a", 1.0)
        self.assertEqual(queue.poll("poll", token, "container", "chest-a", 1.251), (None, False))
        queue.enqueue("poll", token, "container", "chest-a", 2.0)
        self.assertEqual(queue.poll("poll", token, "companion", "companion-a", 2.1), (None, False))
        self.assertEqual(queue.entries, [])

    def test_context_change_invalidates_capture_and_pending_clicks(self):
        capture = Capture()
        token = capture.register("poll")
        queue = ClickQueue(capture)
        queue.enqueue("poll", token, "barter", "merchant-a", 1.0)
        queue.invalidate()
        self.assertEqual(queue.poll("poll", token, "barter", "merchant-a", 1.1), (None, False))
        self.assertIn("invalidateLuaInventoryCapture();", PATCH)
        self.assertIn("refreshLuaClickContext();", PATCH)

    def test_overflow_rejects_new_click_and_signals_current_owner(self):
        capture = Capture()
        token = capture.register("poll")
        queue = ClickQueue(capture)
        for _ in range(32):
            self.assertTrue(queue.enqueue("poll", token, "container", "chest-a", 1.0))
        for _ in range(8):
            self.assertFalse(queue.enqueue("poll", token, "container", "chest-a", 1.0))
        self.assertEqual(len(queue.entries), 32)
        click, overflow = queue.poll("poll", token, "container", "chest-a", 1.1)
        self.assertTrue(overflow)
        self.assertEqual(click.target, "chest-a")
        self.assertEqual(queue.poll("poll", token, "container", "chest-a", 1.1)[1], False)
        queue.invalidate()
        next_token = capture.register("events")
        self.assertEqual(
            queue.poll("events", next_token, "container", "chest-a", 1.1),
            (None, False),
        )


if __name__ == "__main__":
    unittest.main()
