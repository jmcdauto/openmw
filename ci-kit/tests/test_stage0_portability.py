import hashlib
import importlib.util
import pathlib
import unittest
from pathlib import PureWindowsPath


ROOT = pathlib.Path(__file__).resolve().parents[2]
CHECKER_PATH = ROOT / "ci-kit" / "check-stage0.py"
SPEC = importlib.util.spec_from_file_location("check_stage0", CHECKER_PATH)
CHECKER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CHECKER)


class Stage0PortabilityTests(unittest.TestCase):
    def test_windows_relative_path_is_normalized_to_posix(self):
        windows_path = PureWindowsPath(r"ci-kit\ie-drag-paperdoll-clean.patch")
        self.assertEqual(
            CHECKER.normalize_repo_path(windows_path),
            "ci-kit/ie-drag-paperdoll-clean.patch",
        )

    def test_lf_normalized_hash_ignores_crlf_but_detects_content_changes(self):
        lf_content = b"first line\nsecond line\n"
        crlf_content = lf_content.replace(b"\n", b"\r\n")
        expected = hashlib.sha256(lf_content).hexdigest()

        self.assertEqual(
            CHECKER.sha256_bytes(CHECKER.normalize_lf(crlf_content)),
            expected,
        )
        self.assertNotEqual(
            CHECKER.sha256_bytes(CHECKER.normalize_lf(crlf_content + b"corrupt")),
            expected,
        )


if __name__ == "__main__":
    unittest.main()
