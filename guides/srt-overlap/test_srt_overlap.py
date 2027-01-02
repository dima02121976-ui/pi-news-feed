import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from srt_overlap import MAX_BLOCKS, MAX_BYTES

ROOT = Path(__file__).resolve().parent
SAMPLE = (ROOT / "sample.srt").read_bytes().replace(b"\r\n", b"\n")
EXPECTED = b"2 30 200\n9 30 1\n"


def cue(i, start=0, end=1):
    return (f"{i}\n00:00:00,{start:03} --> 00:00:00,{end:03}\nprivate").encode()


class Cli(unittest.TestCase):
    def check(self, data, expected=None):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "input file.srt"
            path.write_bytes(data)
            result = subprocess.run(
                [sys.executable, ROOT / "srt_overlap.py", path],
                capture_output=True, timeout=5, cwd=tmp)
            self.assertEqual(path.read_bytes(), data)
            self.assertEqual(list(Path(tmp).iterdir()), [path])
            self.assertEqual(result.returncode, 2 if expected is None else 0)
            self.assertEqual(result.stdout.replace(b"\r\n", b"\n"), expected or b"")
            self.assertEqual(bool(result.stderr), expected is None)
            self.assertNotIn(b"private", result.stderr)

    def test_nested_and_minute(self):
        self.check(SAMPLE, EXPECTED)

    def test_reverse_bom_crlf(self):
        blocks = SAMPLE.rstrip(b"\n").split(b"\n\n")
        data = b"\n\n".join(reversed(blocks)).replace(b"\n", b"\r\n")
        self.check(b"\xef\xbb\xbf" + data, EXPECTED)

    def test_same_start_and_end(self):
        self.check(b"\n\n".join([cue(12), cue(3), cue(8, 0, 2)]),
                   b"3 12 1\n3 8 1\n8 12 1\n")

    def test_touch(self):
        self.check(cue(7) + b"\n\n" + cue(1, 1, 2), b"")

    def test_invalid_last(self):
        for bad in [cue(30), cue(0), cue(1, 2, 2), cue(1, 2, 1),
                    cue(1).replace(b"00:", b"60:", 2),
                    cue(1).replace(b",", b"."), cue(1).replace(b"private", b" "),
                    b"\xff", b"1", cue(1) + b"\x00"]:
            with self.subTest(bad=bad):
                self.check(SAMPLE + b"\n" + bad)

    def test_format(self):
        for bad in [b"", cue(1) + b"\n" + cue(2), cue(1).replace(b"\n", b"\r")]:
            self.check(bad)

    def test_limits(self):
        data = cue(1).ljust(MAX_BYTES, b"x")
        self.check(data, b"")
        self.check(data + b"x")
        data = b"\n\n".join(cue(i, i, i+1) for i in range(1, MAX_BLOCKS+1))
        self.check(data, b"")
        self.check(data + b"\n\n" + cue(999))


if __name__ == "__main__":
    unittest.main()
