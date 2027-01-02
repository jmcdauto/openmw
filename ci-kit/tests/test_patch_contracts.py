import pathlib
import unittest
from dataclasses import dataclass


ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = (ROOT / "ci-kit/ie-drag-paperdoll-clean.patch").read_text()


def added_function(signature):
    lines = PATCH.splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith("+") and signature in line)
    body = []
    depth = 0
    started = False
    for line in lines[start:]:
        if not line.startswith("+"):
            if started:
                break
            continue
        code = line[1:]
        body.append(code)
        depth += code.count("{") - code.count("}")
        started |= "{" in code
        if started and depth == 0:
            break
    return "\n".join(body)


@dataclass
class Click:
    owner: str
    context: int
    mode: str
    target: str
    expires: float


class ClickQueue:
    """Contract model for the patch's owner/context/expiry queue policy."""

    def __init__(self):
        self.entries = []
        self.context = 0

    def enqueue(self, owner, mode, target, now):
        self.entries.append(Click(owner, self.context, mode, target, now + 0.250))
        self.entries = self.entries[-32:]

    def invalidate(self):
        self.entries.clear()
        self.context += 1

    def poll(self, owner, mode, target, now):
        while self.entries:
            entry = self.entries[0]
            if (entry.context != self.context or entry.expires <= now
                    or entry.mode != mode or entry.target != target):
                self.entries.pop(0)
                continue
            if entry.owner != owner:
                return None
            return self.entries.pop(0)
        return None


class PatchContractTests(unittest.TestCase):
    def test_lua_generation_is_private_but_starter_receives_it(self):
        info = added_function("DragAndDrop::LuaDragInfo DragAndDrop::getLuaDragInfo() const")
        starter = added_function("DragAndDrop::LuaDragResult DragAndDrop::startDragFromLua(")
        self.assertIn("if (!mStartedByLua)", info)
        self.assertIn("info.mGeneration = mGeneration;", info)
        self.assertIn("r.mGeneration = mGeneration;", starter)
        self.assertIn('res["generation"] = static_cast<double>(info.mGeneration);', PATCH)
        self.assertIn("if (info.mGeneration != 0)", PATCH)
        self.assertIn("getGeneration())", PATCH)  # internal revision signature, not Lua output
        self.assertIn("starter-generation-required", PATCH)

    def test_vanilla_generation_remains_exposed(self):
        info = added_function("DragAndDrop::LuaDragInfo DragAndDrop::getLuaDragInfo() const")
        self.assertIn("if (!mStartedByLua)\n            info.mGeneration = mGeneration;", info)
        self.assertIn("vanilla-started drags expose one here", info)

    def test_click_queue_checks_owner_context_expiry_and_is_bounded(self):
        poll = added_function("InventoryWindow::LuaInventoryClick InventoryWindow::pollLuaInventoryClick(")
        enqueue = added_function("void InventoryWindow::enqueueLuaInventoryClick(")
        self.assertIn("pending.mOwner != owner", poll)
        self.assertIn("pending.mContextGeneration != mLuaClickContextGeneration", poll)
        self.assertIn("pending.mExpiresAt <= std::chrono::steady_clock::now()", poll)
        self.assertIn("currentTarget != pending.mTarget", poll)
        self.assertIn("mLuaClickQueue.size() >= 32", enqueue)
        self.assertIn("std::chrono::milliseconds(250)", enqueue)
        self.assertIn("LuaClickOwner::EventPoller", PATCH)
        self.assertIn("LuaClickOwner::PollApi", PATCH)

    def test_matching_owner_and_context_delivers_before_expiry(self):
        queue = ClickQueue()
        queue.enqueue("poll", "barter", "merchant-a", 1.0)
        self.assertIsNone(queue.poll("events", "barter", "merchant-a", 1.1))
        self.assertEqual(queue.poll("poll", "barter", "merchant-a", 1.1).target, "merchant-a")

    def test_expired_or_mismatched_context_click_is_dropped(self):
        queue = ClickQueue()
        queue.enqueue("poll", "container", "chest-a", 1.0)
        self.assertIsNone(queue.poll("poll", "container", "chest-a", 1.251))
        queue.enqueue("poll", "container", "chest-a", 2.0)
        self.assertIsNone(queue.poll("poll", "companion", "companion-a", 2.1))
        self.assertEqual(queue.entries, [])

    def test_capture_owner_change_invalidates_pending_click(self):
        queue = ClickQueue()
        queue.enqueue("poll", "barter", "merchant-a", 1.0)
        queue.invalidate()
        self.assertIsNone(queue.poll("poll", "barter", "merchant-a", 1.1))
        self.assertIn("invalidateLuaClickQueue();", PATCH)
        self.assertIn("refreshLuaClickContext();", PATCH)


if __name__ == "__main__":
    unittest.main()
