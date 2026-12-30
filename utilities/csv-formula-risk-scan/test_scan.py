import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class Scan(unittest.TestCase):
    def check(self, content, expected, delimiter='comma'):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'test data.csv'
            path.write_bytes(content)
            run = subprocess.run([sys.executable, 'csv_formula_risk_scan.py',
                                  str(path), '-d', delimiter],
                                 capture_output=True, text=True, timeout=5)
            self.assertEqual(path.read_bytes(), content)
            self.assertEqual(run.returncode, expected, run.stderr)
            self.assertNotIn('PRIVATE', run.stdout + run.stderr)
            if expected == 2:
                self.assertFalse(run.stdout)
                return
            return json.loads(run.stdout)

    def test_bom_quotes(self):
        data = self.check(b'\xef\xbb\xbf"=1+1","a,""b"""\r\n"x\ny","  @PRIVATE"', 1)
        self.assertEqual(data['first_100'], [
            dict(record=1, column=1, marker='='),
            dict(record=2, column=2, marker='@')])

    def test_delimiters(self):
        for name, sep in [('semicolon',';'), ('tab','\t'), ('pipe','|')]:
            with self.subTest(name=name):
                row = sep.join(['ok','+1','-2','"\t=3"','\u200b＠PRIVATE'])
                self.assertEqual(self.check(row.encode(), 1, name)['risks'], 4)

    def test_plain(self):
        self.assertEqual(self.check('Иван,42,,a@b,1+2,x=y,"a,b"'.encode(), 0)['risks'], 0)

    def test_bad_input(self):
        for value in [b'"PRIVATE', b'\xff', b'a\x00b']:
            with self.subTest(value=value):
                self.check(value, 2)

    def test_limit(self):
        result = self.check(b'=1\n' * 101, 1)
        self.assertEqual(result['risks'], 101)
        self.assertEqual(len(result['first_100']), 100)
