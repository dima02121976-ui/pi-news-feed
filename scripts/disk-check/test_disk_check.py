import os, tempfile, subprocess, sys, json, unittest
from pathlib import Path
from types import SimpleNamespace
from disk_check import capacity, snapshot, format_text

class TestDiskCheck(unittest.TestCase):
    def test_reserved_blocks(self):
        v=capacity(100,20,10,1024,90)
        self.assertEqual(v["available"],10240)
        self.assertEqual(v["reserved"],10240)
        self.assertEqual(v["used_percent_of_user_capacity"],88.9)
        self.assertEqual(v["status"],"ok")
    def test_inode_full_despite_space(self):
        s=SimpleNamespace(f_blocks=100,f_bfree=80,f_bavail=80,f_frsize=4096,f_bsize=4096,f_files=20,f_ffree=0,f_favail=0,f_flag=0)
        v=snapshot("synthetic",reader=lambda _:s)
        self.assertEqual(v["blocks_bytes"]["status"],"ok")
        self.assertEqual(v["inodes"]["status"],"full")
        self.assertIn("inode",format_text(v))
    def test_unknown_inodes(self):
        self.assertIsNone(capacity(0,0,0,1,90))
    def test_inconsistent_values(self):
        self.assertIsNone(capacity(100,10,20,1,90))
    def test_zero_available(self):
        self.assertEqual(capacity(100,10,0,1,90)["status"],"full")
    def test_warning(self):
        self.assertEqual(capacity(100,9,9,1,90)["status"],"warning")
    def test_cli_local_read_only(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"untouched.txt";p.write_text("test")
            before=p.stat().st_mtime_ns
            r=subprocess.run([sys.executable,"disk_check.py","--json",d],capture_output=True,text=True)
            self.assertIn(r.returncode,(0,1))
            j=json.loads(r.stdout)
            self.assertIsNotNone(j["results"][0]["blocks_bytes"])
            self.assertEqual(p.read_text(),"test")
            self.assertEqual(p.stat().st_mtime_ns,before)
    def test_missing_path(self):
        with tempfile.TemporaryDirectory() as d:
            r=subprocess.run([sys.executable,"disk_check.py","--json",str(Path(d)/"missing")],capture_output=True,text=True)
            self.assertEqual(r.returncode,2)
            self.assertIn("error",json.loads(r.stdout)["results"][0])

if __name__=="__main__":unittest.main()
