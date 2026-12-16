import json
import unittest
from pathlib import Path
from replay import experiment, audit, KEY, FAULTS, MAJOR, EVIDENCE, SEEDS, INDEPENDENT, digest
from followup import additional_witnesses, without_review, pair_baseline


class TestStudy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.results = experiment()

    def test_frozen(self):
        self.assertEqual(digest([KEY, FAULTS, EVIDENCE, sorted(MAJOR), INDEPENDENT, SEEDS]),
                         '5b6cff6831328cc9f2bc6586ab8722455e2d4a3ff57d6be93f2a7ba339b704d3')
        self.assertEqual(self.results,json.loads(Path(__file__).with_name('evidence.json').read_text(encoding='utf-8')))

    def test_accounting(self):
        for trial in self.results:
            self.assertEqual(len(trial['rows']),20)
            for stage,s in trial['summary'].items():
                self.assertEqual(s['detected']+len(s['code_missed']),8)
                self.assertEqual(s['fixes']+s['reruns']+len(s['human']),
                                 10-len(s['unsafe'])+len(s['false_alarm']))
            for row in trial['rows']:
                verdicts = list(row['decision'].values())
                stopped = [v!='pass' for v in verdicts]
                self.assertEqual(stopped,sorted(stopped))
                self.assertEqual(bool(row['audit']),row['ticket'] in EVIDENCE)
                self.assertEqual(row['decision']['E']=='fix',row['ticket'] in FAULTS)

    def test_controls(self):
        self.assertEqual(set(without_review()[1]),set(FAULTS))
        self.assertEqual(pair_baseline()[1],91)
        self.assertEqual([r['ticket'] for r in additional_witnesses(self.results)],['V05','V09'])

    def test_bad_receipt(self):
        receipt = dict(ticket='1',revision='old',tests=[],claimed=1,success=False)
        self.assertEqual(audit('2','new',['mixed'],receipt),['ticket','revision','scope','count','status'])
