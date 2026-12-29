import builtins
import contextlib
import io
import json
import os
import socket
import unittest
from unittest.mock import patch

import transfer_eta as te


class TransferTests(unittest.TestCase):
    def eta(self, v, vu, r, ru, e="100"):
        return te.estimate(v, vu, r, ru, e)

    def test_mb_mbps(self):
        self.assertEqual(self.eta("100", "MB", "100", "Mbps")["ideal_seconds_ceiling"], 8)

    def test_mib_mibps(self):
        self.assertEqual(self.eta("1", "MiB", "1", "MiB/s")["ideal_seconds_ceiling"], 1)

    def test_gb_gbps(self):
        self.assertEqual(self.eta("1", "GB", "1", "Gbps")["ideal_seconds_ceiling"], 8)

    def test_si_binary_distinct(self):
        self.assertEqual(self.eta("1", "MiB", "1", "Mbps")["ideal_seconds_ceiling"], 9)
        self.assertEqual(self.eta("1", "MB", "1", "Mbps")["ideal_seconds_ceiling"], 8)

    def test_byte_bit_distinct(self):
        self.assertEqual(self.eta("1", "MB", "1", "MB/s")["ideal_seconds_ceiling"], 1)
        self.assertEqual(self.eta("1", "MB", "1", "Mbps")["ideal_seconds_ceiling"], 8)

    def test_binary_bit_rate(self):
        self.assertEqual(self.eta("1", "MiB", "8", "Mibit/s")["ideal_seconds_ceiling"], 1)

    def test_fractional_volume(self):
        self.assertEqual(self.eta("0.5", "MB", "1", "Mbps")["ideal_seconds_ceiling"], 4)

    def test_fractional_rate(self):
        self.assertEqual(self.eta("1", "MB", "0.5", "Mbps")["ideal_seconds_ceiling"], 16)

    def test_decimal_fraction_exact(self):
        self.assertEqual(self.eta("0.000001", "MB", "8", "bps")["ideal_seconds_ceiling"], 1)

    def test_fractional_mib_model(self):
        self.assertEqual(self.eta("0.1", "MiB", "1", "MiB/s")["ideal_seconds_ceiling"], 1)

    def test_ceiling(self):
        self.assertEqual(self.eta("1", "B", "3", "bps")["ideal_seconds_ceiling"], 3)

    def test_subsecond(self):
        self.assertEqual(self.eta("1", "B", "100", "bps")["ideal_seconds_ceiling"], 1)

    def test_zero_volume(self):
        q = self.eta("0", "B", "100", "Mbps", "75")
        self.assertEqual((q["ideal_seconds_ceiling"], q["scenario_seconds_ceiling"]), (0, 0))

    def test_zero_rate(self):
        for v in ("0", "1"):
            with self.assertRaisesRegex(te.InputError, "rate_out_of_range"):
                self.eta(v, "B", "0", "bps")

    def test_efficiency_half(self):
        q = self.eta("100", "MB", "100", "Mbps", "50")
        self.assertEqual((q["ideal_seconds_ceiling"], q["scenario_seconds_ceiling"]), (8, 16))

    def test_efficiency_fraction(self):
        q = self.eta("100", "MB", "100", "Mbps", "62.5")
        self.assertEqual(q["scenario_seconds_ceiling"], 13)

    def test_efficiency_round_after_division(self):
        # Ideal = 8/9 s, 90% scenario = 80/81 s: both round once to 1.
        q = self.eta("1", "B", "9", "bps", "90")
        self.assertEqual((q["ideal_seconds_ceiling"], q["scenario_seconds_ceiling"]), (1, 1))

    def test_efficiency_min(self):
        self.assertEqual(self.eta("1", "B", "8", "bps", "1")["scenario_seconds_ceiling"], 100)

    def test_efficiency_max_default(self):
        q = self.eta("1", "MB", "1", "Mbps")
        self.assertEqual(q["ideal_seconds_ceiling"], q["scenario_seconds_ceiling"])

    def test_efficiency_normalized(self):
        self.assertEqual(self.eta("1", "B", "1", "bps", "80.00")["efficiency_percent"], "80")
        self.assertEqual(self.eta("1", "B", "1", "bps", "100")["efficiency_percent"], "100")

    def test_efficiency_below_min(self):
        for v in ("0", "0.99"):
            with self.assertRaisesRegex(te.InputError, "efficiency_out_of_range"):
                self.eta("1", "B", "1", "bps", v)

    def test_efficiency_above_max(self):
        with self.assertRaisesRegex(te.InputError, "efficiency_out_of_range"):
            self.eta("1", "B", "1", "bps", "100.000001")

    def test_reject_negative(self):
        for args in [("-1","B","1","bps"), ("1","B","-1","bps")]:
            with self.assertRaisesRegex(te.InputError, "invalid_number"):
                self.eta(*args)

    def test_reject_nan_inf(self):
        for v in ("NaN","Inf","Infinity","nan"):
            with self.assertRaisesRegex(te.InputError, "invalid_number"):
                self.eta(v, "B", "1", "bps")

    def test_reject_noncanonical_decimal(self):
        for v in ("1e3", "1,5", "01", ".5", "1.", "+1", " 1", "1 ", "1_000", "١", "1\n", ""):
            with self.subTest(v=v), self.assertRaisesRegex(te.InputError, "invalid_number"):
                self.eta(v, "B", "1", "bps")

    def test_reject_huge_and_precision(self):
        for v in ("1"*5000, "1000000000000", "1.1234567"):
            with self.subTest(n=len(v)), self.assertRaisesRegex(te.InputError, "invalid_number"):
                self.eta(v, "B", "1", "bps")

    def test_volume_max(self):
        self.assertEqual(self.eta("1000000", "TB", "1", "Tbps")["ideal_seconds_ceiling"], 8000000)

    def test_volume_limit(self):
        with self.assertRaisesRegex(te.InputError, "volume_out_of_range"):
            self.eta("1000000.000001", "TB", "1", "Tbps")

    def test_rate_max(self):
        self.assertEqual(self.eta("1", "B", "1000", "Tbps")["ideal_seconds_ceiling"], 1)

    def test_rate_limit(self):
        with self.assertRaisesRegex(te.InputError, "rate_out_of_range"):
            self.eta("1", "B", "1000.000001", "Tbps")

    def test_duration_limit(self):
        with self.assertRaisesRegex(te.InputError, "duration_out_of_range"):
            self.eta("1", "TB", "0.000001", "bps")

    def test_exact_duration_limit(self):
        self.assertEqual(self.eta("125", "MB", "0.000001", "bps")["ideal_seconds_ceiling"], 10**15)

    def test_noncanonical_units(self):
        for args in [("1","KB","1","Mbps"),("1","mb","1","Mbps"),("1","MB","1","mbps"),("1","MB","1","MBps"),("1","MB","1","B")]:
            with self.subTest(args=args), self.assertRaises(te.InputError):
                self.eta(*args)

    def test_duration_format(self):
        self.assertEqual(te.format_duration(90061), "1d 01:01:01")
        self.assertEqual(te.format_duration(0), "0d 00:00:00")

    def test_no_access_network_or_file(self):
        with patch.object(builtins, "open", side_effect=AssertionError), patch.object(os, "open", side_effect=AssertionError), patch.object(socket, "socket", side_effect=AssertionError):
            self.assertEqual(self.eta("100", "MB", "100", "Mbps")["scenario_seconds_ceiling"], 8)

    def test_cli_json(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(te.main(["100","MB","100","Mbps","--efficiency","50","--json"]), 0)
        q=json.loads(out.getvalue())
        self.assertEqual(q, self.eta("100","MB","100","Mbps","50"))

    def test_cli_text(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(te.main(["1","MiB","1","MiB/s"]), 0)
        self.assertIn("1 с",out.getvalue())
        self.assertIn("не фактическое измерение",out.getvalue())

    def test_cli_invalid_number_redacted(self):
        out, err=io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            self.assertEqual(te.main(["private-input","B","1","bps","--json"]), 2)
        self.assertEqual(out.getvalue(),"")
        self.assertNotIn("private-input",err.getvalue())

    def test_cli_bad_unit_redacted(self):
        err=io.StringIO()
        with contextlib.redirect_stderr(err), self.assertRaises(SystemExit) as ex:
            te.main(["1","private-unit","1","bps"])
        self.assertEqual(ex.exception.code,2)
        self.assertNotIn("private-unit",err.getvalue())


if __name__ == "__main__":
    unittest.main()
