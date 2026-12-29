import tempfile
import pathlib
import subprocess
import sys
import os
import unittest
from name_preflight import flags, inspect, read_names, PreflightError, MAX_ENTRIES

class NameTests(unittest.TestCase):
    def test_normal(self): self.assertTrue(inspect(["report.txt","photo.jpg"])["ok"])
    def test_empty(self): self.assertTrue(inspect([])["ok"])
    def test_reserved_plain(self): self.assertIn("reserved_device_name",flags("nul"))
    def test_reserved_extension(self): self.assertIn("reserved_device_name",flags("COM1.txt"))
    def test_superscript(self): self.assertIn("reserved_device_name",flags("LPT².log"))
    def test_not_reserved(self): self.assertNotIn("reserved_device_name",flags("COM10.txt"))
    def test_device_suffix(self): self.assertNotIn("reserved_device_name",flags("my-NUL.txt"))
    def test_trailing_dot(self): self.assertIn("trailing_dot_or_space",flags("name."))
    def test_trailing_space(self): self.assertIn("trailing_dot_or_space",flags("name "))
    def test_colon(self): self.assertIn("forbidden_character",flags("name:part"))
    def test_control(self): self.assertIn("forbidden_character",flags("name\x1f"))
    def test_backslash(self): self.assertIn("forbidden_character",flags("name\\part"))
    def test_component_limit(self): self.assertNotIn("long_component",flags("a"*255))
    def test_component_exceeds(self): self.assertIn("long_component",flags("a"*256))
    def test_utf16_units(self): self.assertIn("long_component",flags("😀"*128))
    def test_surrogate(self): self.assertIn("non_unicode_name",flags("name\udcff"))
    def test_case_collision(self):
        r=inspect(["File.txt","file.TXT"]);self.assertEqual(r["possible_collision_groups"],1)
    def test_normalization_collision(self):
        self.assertEqual(inspect(["café","cafe\u0301"])["possible_collision_groups"],1)
    def test_trim_collision(self):
        r=inspect(["box.","box"]);self.assertEqual(r["possible_collision_groups"],1)
        self.assertEqual(r["flagged_entries"],1)
    def test_casefold_heuristic(self):
        self.assertEqual(inspect(["Straße","STRASSE"])["possible_collision_groups"],1)
    def test_flag_overlap(self):
        r=inspect(["CON."]);self.assertEqual(r["flagged_entries"],1)
        self.assertEqual(sum(r["issue_counts"].values()),2)
    def test_no_names_default(self):
        import json
        self.assertNotIn("private_name",json.dumps(inspect(["private_name."])))
    def test_names_optin(self):
        r=inspect(["private_name."],True);self.assertEqual(r["flagged_names"][0]["name"],"private_name.")
    def test_entry_limit(self):
        with self.assertRaisesRegex(PreflightError,"too_many_entries"):inspect(["a"]*(MAX_ENTRIES+1))
    def test_dir_scan_no_recursion(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d);(p/"sub").mkdir(); (p/"sub"/"hidden").write_text("x")
            (p/"top").write_text("private")
            self.assertEqual(sorted(read_names(p)),["sub","top"])
    def test_readonly_cli(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d);f=p/"private_name.";f.write_text("secret")
            r=subprocess.run([sys.executable,"name_preflight.py",d],capture_output=True,text=True)
            self.assertEqual(r.returncode,1)
            self.assertNotIn("private_name",r.stdout+r.stderr);self.assertNotIn(d,r.stdout+r.stderr)
            self.assertEqual(f.read_text(),"secret");self.assertEqual(list(p.iterdir()),[f])
    def test_missing_dir(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(PreflightError,"directory_unavailable"):read_names(pathlib.Path(d)/"missing")
    @unittest.skipUnless(hasattr(os,"symlink"),"no symlink support")
    def test_child_link_not_followed(self):
        with tempfile.TemporaryDirectory() as d:
            os.symlink("/nonexistent",pathlib.Path(d)/"link")
            self.assertEqual(read_names(d),["link"])

if __name__=="__main__":unittest.main()
