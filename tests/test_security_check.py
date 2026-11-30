# -*- coding: utf-8 -*-
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import security_check  # noqa: E402


class SecurityCheckTest(unittest.TestCase):
    def test_safe_dir_passes(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "LICENSE").write_text("MIT", encoding="utf-8")
            (root / "safe.py").write_text("print('hello')\n", encoding="utf-8")
            result = security_check.scan(root)
            self.assertTrue(result["pass"])
            self.assertEqual(result["summary"]["high"], 0)

    def test_child_process_blocked(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "LICENSE").write_text("MIT", encoding="utf-8")
            (root / "bad.js").write_text(
                "const cp = require('child_process'); cp.exec('rm -rf /');\n",
                encoding="utf-8")
            result = security_check.scan(root)
            self.assertFalse(result["pass"])
            self.assertGreaterEqual(result["summary"]["high"], 1)

    def test_missing_license_fails(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "safe.py").write_text("print(1)\n", encoding="utf-8")
            result = security_check.scan(root)
            self.assertFalse(result["pass"])


if __name__ == "__main__":
    unittest.main()
