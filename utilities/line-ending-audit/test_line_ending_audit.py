import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import line_ending_audit as app


class AuditTests(unittest.TestCase):
    def test_counts(self):
        for data, style, lf, pair, cr, final in [
            (b"", "empty", 0, 0, 0, False),
            (b"x", "none", 0, 0, 0, False),
            (b"a\n\n", "LF", 2, 0, 0, True),
            (b"a\r\nb\r\n", "CRLF", 0, 2, 0, True),
            (b"a\rb", "CR", 0, 0, 1, False),
            (b"\r\r\n\nx", "mixed", 1, 1, 1, False),
            ("﻿ёж\n".encode(), "LF", 1, 0, 0, True),
        ]:
            with self.subTest(style=style):
                self.assertEqual(app.inspect_bytes(data), dict(
                    LF=lf, CRLF=pair, CR=cr, style=style, final=final))

    def test_binary(self):
        for data in (b"x\0", b"\xff"):
            self.assertIn("error", app.inspect_bytes(data))

    def test_limit(self):
        self.assertEqual(app.inspect_bytes(b"x" * app.LIMIT)["style"], "none")
        self.assertEqual(app.inspect_bytes(b"x" * (app.LIMIT + 1)), {"error": "size"})

    def test_denied(self):
        with patch("os.lstat", side_effect=PermissionError("private")):
            self.assertEqual(app.audit("private"), {"error": "input"})

    def test_cli_private_read_only(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "private")
            for data, code in [(b"secret\n", 0), (b"secret\r\n\n", 1),
                               (b"\0", 2), (b"x" * (app.LIMIT + 1), 2)]:
                path.write_bytes(data)
                before = path.stat().st_mtime_ns
                self.run_cli(code, path)
                self.assertEqual(path.read_bytes(), data)
                self.assertEqual(path.stat().st_mtime_ns, before)
                self.assertEqual(list(path.parent.iterdir()), [path])
            self.run_cli(2, folder)
            self.run_cli(2, folder + "/private-missing")
            self.run_cli(2)
            self.run_cli(2, "private", "private")

    def run_cli(self, code, *args):
        run = subprocess.run([sys.executable, "-B", app.__file__, *args],
                             capture_output=True, timeout=10)
        self.assertEqual(run.returncode, code)
        self.assertEqual(run.stderr, b"")
        self.assertIsInstance(json.loads(run.stdout), dict)
        for token in (b"secret", b"private"):
            self.assertNotIn(token, run.stdout)
