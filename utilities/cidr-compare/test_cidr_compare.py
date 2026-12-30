import json
from pathlib import Path
import subprocess
import sys
import unittest


class CLI(unittest.TestCase):
    def invoke(self, *args):
        return subprocess.run([sys.executable, str(Path(__file__).with_name(
            'cidr_compare.py')), *args], capture_output=True, text=True, timeout=5)

    def test_networks(self):
        for a, b, relation, common, count in [
            ('192.0.2.0/24','192.0.2.128/25','b_inside_a','192.0.2.128/25',128),
            ('192.0.2.0/25','192.0.2.128/25','disjoint',None,0),
            ('192.0.2.1/32','0.0.0.0/0','a_inside_b','192.0.2.1/32',1),
            ('2001:db8::/64','2001:db8::/32','a_inside_b','2001:db8::/64',2**64),
            ('::/0','0::/0','equal','::/0',2**128),
            ('::/128','::1/128','disjoint',None,0),
        ]:
            with self.subTest(a=a, b=b):
                result = self.invoke(a, b)
                self.assertEqual(result.returncode, 0, result.stderr)
                data = json.loads(result.stdout)
                self.assertEqual((data['relation'], data['intersection'], data['addresses']),
                                 (relation, common, str(count)))

    def test_errors(self):
        for value in ['::/0','192.0.2.1/24','999.0.0.0/8','0.0.0.0/33',
                      '::/129','example.org','192.0.2.1','fe80::%eth0/64','']:
            with self.subTest(value=value):
                result = self.invoke(value, '0.0.0.0/0')
                self.assertEqual(result.returncode, 2)
                self.assertFalse(result.stdout)
                self.assertIn('error:', result.stderr)
