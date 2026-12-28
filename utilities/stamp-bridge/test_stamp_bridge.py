import os
import subprocess
import sys
import unittest
from stamp_bridge import convert, StampError

class StampTests(unittest.TestCase):
    def err(self, code, text, kind="iso", to="UTC", src=None, fold=None):
        with self.assertRaisesRegex(StampError, "^"+code+"$"):
            convert(text, kind, to, src, fold)
    def test_midnight(self):
        self.assertEqual(convert("2026-12-28T22:30:00Z","iso","Europe/Moscow")["local_date"],"2026-12-29")
    def test_offset(self):
        self.assertEqual(convert("2026-12-28T19:00:00+03:00","iso","UTC")["utc"],"2026-12-28T16:00:00Z")
    def test_naive_moscow(self):
        self.assertEqual(convert("2026-12-28T19:00:00","iso","UTC","Europe/Moscow")["utc"],"2026-12-28T16:00:00Z")
    def test_naive_rejected(self): self.err("source_zone_required","2026-12-28T19:00:00")
    def test_double_zone(self): self.err("source_option_not_allowed","2026-12-28T19:00:00Z",src="UTC")
    def test_gap(self): self.err("nonexistent_local_time","2026-03-08T02:30:00",src="America/New_York")
    def test_fold_rejected(self): self.err("ambiguous_local_time","2026-11-01T01:30:00",src="America/New_York")
    def test_fold_earlier(self):
        self.assertEqual(convert("2026-11-01T01:30:00","iso","UTC","America/New_York",0)["utc"],"2026-11-01T05:30:00Z")
    def test_fold_later(self):
        self.assertEqual(convert("2026-11-01T01:30:00","iso","UTC","America/New_York",1)["utc"],"2026-11-01T06:30:00Z")
    def test_fold_not_needed(self): self.err("fold_not_needed","2026-12-28T19:00:00",src="UTC",fold=0)
    def test_target_fold(self):
        self.assertEqual(convert("2026-11-01T06:30:00Z","iso","America/New_York")["local_fold"],1)
    def test_unix_zero(self): self.assertEqual(convert("0","seconds","UTC")["utc"],"1970-01-01T00:00:00Z")
    def test_millis(self): self.assertEqual(convert("1234","milliseconds","UTC")["unix_microseconds"],1234000)
    def test_negative_millis(self): self.assertEqual(convert("-1","milliseconds","UTC")["unix_microseconds"],-1000)
    def test_far_millis_exact(self):
        self.assertEqual(convert("253402300799999","milliseconds","UTC")["utc"],"9999-12-31T23:59:59.999000Z")
    def test_microseconds(self): self.assertEqual(convert("1970-01-01T00:00:00.000001Z","iso","UTC")["unix_microseconds"],1)
    def test_negative_microseconds(self): self.assertEqual(convert("1969-12-31T23:59:59.999999Z","iso","UTC")["unix_microseconds"],-1)
    def test_leap_second(self): self.err("invalid_iso","2026-12-28T23:59:60Z")
    def test_bad_date(self): self.err("invalid_iso","2026-02-29T23:59:00Z")
    def test_bad_offset(self): self.err("invalid_offset","2026-12-28T19:00:00+00:60")
    def test_unknown_offset(self): self.err("invalid_offset","2026-12-28T19:00:00-00:00")
    def test_date_only(self): self.err("invalid_iso","2026-12-28")
    def test_unknown_zone(self): self.err("zone_unavailable","0","seconds","Invalid/No_Zone")
    def test_path_zone(self): self.err("invalid_zone","0","seconds","../../etc/passwd")
    def test_decimal_unix(self): self.err("invalid_unix","1.5","seconds")
    def test_overflow(self): self.err("timestamp_out_of_range","999999999999999999","seconds")
    def test_unix_options(self): self.err("source_option_not_allowed","0","seconds",src="UTC")
    def test_cli_no_echo(self):
        p=subprocess.run([sys.executable,"stamp_bridge.py","--iso","SECRET_MARKER","--to","UTC"],capture_output=True,text=True)
        self.assertEqual(p.returncode,2)
        self.assertNotIn("SECRET_MARKER",p.stdout+p.stderr)
        self.assertIn("invalid_iso",p.stdout)
    def test_cli_negative(self):
        p=subprocess.run([sys.executable,"stamp_bridge.py","--unix-milliseconds=-1","--to","UTC"],capture_output=True,text=True)
        self.assertEqual(p.returncode,0)
        self.assertIn('"unix_microseconds": -1000',p.stdout)
if __name__ == "__main__": unittest.main()
