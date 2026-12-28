import tempfile,unittest,subprocess,json,sys
from pathlib import Path
from unittest.mock import patch
import pinews_thermal_snapshot as m
class Thermal(unittest.TestCase):
    def test_milli(self): self.assertEqual(m.parse_milli("53421\n"),53.421)
    def test_milli_negative(self): self.assertEqual(m.parse_milli("-1000"),-1)
    def test_milli_zero(self): self.assertEqual(m.parse_milli("0"),0)
    def test_milli_invalid(self):
        for x in ("", "NaN", "12.5", "50000 C", "9"*20, "301000", "-273151"):
            with self.subTest(x=x),self.assertRaises(ValueError): m.parse_milli(x)
    def test_pi_temp_quote(self): self.assertEqual(m.parse_pi_temp("temp=49.6'C\n"),49.6)
    def test_pi_temp_no_quote(self): self.assertEqual(m.parse_pi_temp("temp=49.6C"),49.6)
    def test_pi_temp_invalid(self):
        for x in ("temp=nanC","49.6","temp=301C","temp=49.6F"):
            with self.subTest(x=x),self.assertRaises(ValueError): m.parse_pi_temp(x)
    def test_zero_flags(self):
        self.assertEqual(m.parse_throttle("throttled=0x0")["current"],[])
        self.assertEqual(m.parse_throttle("throttled=0x0")["historical"],[])
    def test_all_current_bits(self):
        x=m.parse_throttle("throttled=0xf")
        self.assertEqual(x["current"],list(m.FLAGS.values()));self.assertEqual(x["historical"],[])
    def test_all_history_bits(self):
        x=m.parse_throttle("throttled=0xf0000")
        self.assertEqual(x["current"],[]);self.assertEqual(x["historical"],list(m.FLAGS.values()))
    def test_unknown_bits(self): self.assertEqual(m.parse_throttle("throttled=0x80000010")["unknown_bits"],"0x80000010")
    def test_invalid_mask(self):
        for x in ("throttled=0x","throttled=0x100000000","0x0","throttled=-1"):
            with self.subTest(x=x),self.assertRaises(ValueError): m.parse_throttle(x)
    def test_linux_fixture(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"thermal_zone0";p.mkdir()
            (p/"type").write_text("cpu-thermal");(p/"temp").write_text("42000")
            x=m.linux_snapshot(Path(t));self.assertTrue(x["complete"]);self.assertEqual(x["zones"][0]["celsius"],42)
    def test_linux_missing(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"thermal_zone7";p.mkdir();(p/"type").write_text("cpu-thermal")
            x=m.linux_snapshot(Path(t));self.assertFalse(x["complete"]);self.assertIsNone(x["zones"][0]["celsius"]);self.assertEqual(m.code(x),2)
    def test_linux_empty(self):
        with tempfile.TemporaryDirectory() as t: self.assertEqual(m.code(m.linux_snapshot(Path(t))),2)
    def test_linux_invalid_type(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"thermal_zone1";p.mkdir();(p/"type").write_text("bad type");(p/"temp").write_text("42000")
            x=m.linux_snapshot(Path(t));self.assertFalse(x["complete"]);self.assertIsNone(x["zones"][0]["type"])
    def test_pi_normal(self):
        x=m.pi_snapshot({"measure_temp":"temp=37.1'C","get_throttled":"throttled=0x0"}.__getitem__)
        self.assertTrue(x["complete"]);self.assertEqual(m.code(x),0)
    def test_pi_historical(self): self.assertEqual(m.code(m.demo()),1)
    def test_pi_partial(self):
        def fake(name):
            if name=="measure_temp": raise FileNotFoundError()
            return "throttled=0x0"
        x=m.pi_snapshot(fake);self.assertIsNone(x["soc_celsius"]);self.assertEqual(m.code(x),2)
    def test_pi_timeout(self):
        def fake(name): raise subprocess.TimeoutExpired(name,3)
        self.assertEqual(len(m.pi_snapshot(fake)["errors"]),2)
    def test_fixed_command(self):
        with patch.object(m.subprocess,"run") as mock:
            mock.return_value.stdout="throttled=0x0"
            self.assertEqual(m.fixed_command("get_throttled"),"throttled=0x0")
            self.assertEqual(mock.call_args.args[0],["vcgencmd","get_throttled"])
            self.assertTrue(mock.call_args.kwargs["check"]);self.assertEqual(mock.call_args.kwargs["timeout"],3)
            self.assertFalse(mock.call_args.kwargs.get("shell",False))
    def test_demo_cli(self):
        result=subprocess.run([sys.executable,str(Path(m.__file__)),"--demo"],capture_output=True,text=True)
        self.assertEqual(result.returncode,1);out=json.loads(result.stdout);self.assertEqual(out["source"],"synthetic_demo_not_a_measurement")
        self.assertEqual(out["soc_celsius"],52.4);self.assertEqual(out["throttle"]["current"],[])
if __name__=="__main__": unittest.main()
