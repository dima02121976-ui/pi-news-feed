import tempfile
import pathlib
import subprocess
import sys
import os
import unittest
from table_shape import inspect, read_regular, ShapeError, MAX_BYTES, MAX_COLUMNS
class ShapeTests(unittest.TestCase):
    def code(self,s,code,**kw):
        raw=s.encode() if isinstance(s,str) else s
        self.assertEqual(inspect(raw,**kw)["code"],code)
    def test_basic(self):
        r=inspect(b"a,b\n1,2\n");self.assertEqual((r["columns"],r["data_records"]),(2,1))
    def test_semicolon(self):
        self.assertTrue(inspect(b"a;b\n1;2",delimiter="semicolon")["ok"])
    def test_tab(self):
        self.assertTrue(inspect(b"a\tb\n1\t2",delimiter="tab")["ok"])
    def test_no_header(self):
        self.assertEqual(inspect(b"1,1\n2,2",header=False)["data_records"],2)
    def test_header_only(self):
        self.assertEqual(inspect(b"a,b")["data_records"],0)
    def test_utf8_bom(self):
        self.assertTrue(inspect(b"\xef\xbb\xbfa,b\n1,2")["ok"])
    def test_non_ascii(self):
        self.assertTrue(inspect("имя,цена\nтовар,2".encode())["ok"])
    def test_crlf(self): self.assertTrue(inspect(b"a,b\r\n1,2\r\n")["ok"])
    def test_multiline(self):
        self.assertTrue(inspect(b'a,b\n"x\ny",2\n')["ok"])
    def test_quoted_delimiter(self):
        self.assertTrue(inspect(b'a,b\n"x,y",2\n')["ok"])
    def test_escaped_quote(self):
        self.assertTrue(inspect(b'a,b\n"x""y",2\n')["ok"])
    def test_short(self): self.code("a,b\n1","column_count_mismatch")
    def test_long(self):
        r=inspect(b"a,b\n1,2,3")
        self.assertEqual((r["code"],r["actual_columns"],r["record_number"]),( "column_count_mismatch",3,2))
    def test_multiline_position(self):
        r=inspect(b'a,b\n"x\ny",2\n1')
        self.assertEqual((r["physical_line_end"],r["record_number"]),(4,3))
    def test_duplicate(self): self.code("Name, name \n1,2","duplicate_header")
    def test_header_empty(self): self.code("a, \n1,2","empty_header")
    def test_empty_record(self): self.code("a,b\n\n1,2","empty_record")
    def test_empty_file(self): self.code(b"","empty_file")
    def test_bom_only(self): self.code(b"\xef\xbb\xbf","empty_file")
    def test_invalid_utf8(self): self.code(b"a,\xff","invalid_utf8")
    def test_nul(self): self.code(b"a,b\n1,\x00","nul_byte")
    def test_bad_quote(self): self.code('a,b\n"x,2','csv_parse_error')
    def test_after_quote(self): self.code('a,b\n"x"y,2','csv_parse_error')
    def test_column_limit(self):
        self.code(",".join(str(i) for i in range(MAX_COLUMNS+1)),"too_many_columns")
    def test_limit(self):
        with self.assertRaisesRegex(ShapeError,"file_too_large"): inspect(b"a"*(MAX_BYTES+1))
    def test_directory(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ShapeError,"not_regular_file"): read_regular(d)
    @unittest.skipUnless(hasattr(os,"mkfifo"),"no FIFO support")
    def test_fifo(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"fifo";os.mkfifo(p)
            with self.assertRaisesRegex(ShapeError,"not_regular_file"): read_regular(p)
    def test_readonly_and_redacted_cli(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"private_marker.csv";b=b"SecretHeader,b\nSecretValue"
            p.write_bytes(b);r=subprocess.run([sys.executable,"table_shape.py",str(p)],capture_output=True,text=True)
            self.assertEqual(r.returncode,1)
            self.assertNotIn("Secret",r.stdout+r.stderr);self.assertNotIn("private_marker",r.stdout+r.stderr)
            self.assertEqual(p.read_bytes(),b)
if __name__=="__main__":unittest.main()
