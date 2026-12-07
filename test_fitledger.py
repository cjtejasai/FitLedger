import unittest
import json
import subprocess
import sys
from copy import deepcopy
from pathlib import Path
from fitledger import assess

ROOT = Path(__file__).parent

class TestFitLedger(unittest.TestCase):
    def setUp(self):
        self.spec = json.loads((ROOT / 'workload.json').read_text())
        self.offers = json.loads((ROOT / 'offers.json').read_text())

    def test_fixture(self):
        result = assess(self.spec, self.offers)
        self.assertEqual(result['estimated_kv_gib'], 4)
        self.assertEqual(result['estimated_required_gib'], 12)
        self.assertEqual([o['status'] for o in result['offers']], ['passes_supplied_evidence','needs_evidence','needs_evidence','reject'])

    def test_low_throughput(self):
        self.offers[0]['benchmark']['per_user_tps'] = 5
        self.assertEqual(assess(self.spec, self.offers[:1])['offers'][0]['status'], 'reject')

    def test_peak(self):
        self.offers[0]['benchmark']['peak_pool_gib'] = 25
        self.assertEqual(assess(self.spec, self.offers[:1])['offers'][0]['status'], 'reject')

    def test_short_run(self):
        self.offers[0]['benchmark']['runs'] = 1
        self.assertEqual(assess(self.spec, self.offers[:1])['offers'][0]['status'], 'needs_evidence')

    def test_negative_value(self):
        self.spec['model']['resident_gib'] = -1
        with self.assertRaises(ValueError):
            assess(self.spec,self.offers)

    def test_invalid_context(self):
        self.spec['workload']['context_tokens'] = True
        with self.assertRaises(ValueError):
            assess(self.spec,self.offers)

    def test_no_source(self):
        self.offers[0]['benchmark']['source'] = ''
        self.assertEqual(assess(self.spec,self.offers[:1])['offers'][0]['status'], 'needs_evidence')

    def test_disk(self):
        self.offers[0]['free_disk_gib'] = 1
        self.assertEqual(assess(self.spec,self.offers[:1])['offers'][0]['status'], 'reject')

    def test_cli(self):
        result = subprocess.run([sys.executable,'fitledger.py','workload.json','offers.json'],cwd=ROOT,capture_output=True,text=True,check=True)
        self.assertEqual(json.loads(result.stdout), assess(self.spec,self.offers))

if __name__ == '__main__':
    unittest.main()
