"""Research-tool safety, provenance and evidence-completeness checks."""
import json
import unittest
from unittest.mock import patch
from phase import PHASE,ROOT,NATIVE,sha
import source as s
import compare_accepted
import analyze_inputs
import analyze_traces


class ToolingTests(unittest.TestCase):
    def test_arithmetic_python2_division(self):
        self.assertEqual(s.scalar({'lambda':'lambda level: (level + 2) / 2'},3),2)
        self.assertEqual(s.scalar({'lambda':'lambda level: (level + 2) / 2.0'},3),2.5)

    def test_calls_fail_closed(self):
        for expr in ["lambda x: __import__('os')",'lambda x: f(x)','lambda x: x.real','lambda x: x[0]']:
            with self.subTest(expr=expr),self.assertRaises(ValueError):s.validate_lambda(expr)

    def test_unknown_signatures_fail_closed(self):
        for expr in ['lambda x,y: x','lambda x=2: x','lambda x,*args: x','lambda x,**kw: x','lambda x,*,y: x']:
            with self.subTest(expr=expr),self.assertRaises(ValueError):s.validate_lambda(expr)

    def test_non_numeric_lambdas_fail_closed(self):
        for expr in ["lambda x: 'text'",'lambda x: None','lambda x: True','lambda x: [x]','lambda x: x if x else 0']:
            with self.subTest(expr=expr),self.assertRaises(ValueError):s.validate_lambda(expr)

    def test_resolution_is_hash_gated(self):
        with patch.object(s.view,'resolve',return_value=(PHASE/'source.py','untrusted')):
            with self.assertRaises(AssertionError):s.resolve('unlocked/recovered.py')

    def test_all_source_pins(self):
        for name,r in s.LOCK['sources'].items():self.assertEqual(sha(ROOT/r['path']),r['sha256'],name)

    def test_1001_agrees_with_accepted_data(self):
        self.assertTrue(compare_accepted.derive()['passed'])

    def test_pool_and_checklist_coverage(self):
        p=json.loads((PHASE/'pipeline_summary.json').read_text())
        self.assertEqual(p['hero_count'],32);self.assertEqual(p['checklist_count'],13)
        count=0
        for path in (PHASE/'checklists').glob('*.json'):
            r=json.loads(path.read_text());self.assertEqual(r['action_call_count'],r['independent_lexical_count']);count+=r['action_call_count']
        self.assertEqual(count,147)

    def test_case_matrix_all_required_variants(self):
        ids={r['id'] for r in json.loads((PHASE/'cases.json').read_text())['cases']}
        self.assertTrue({'shape-'+str(i) for i in range(1,5)}<=ids)
        self.assertTrue({'missile-'+str(i) for i in [2,8,3,6,5,4,9,1,15,7]}<=ids)
        self.assertTrue({'force_move-'+v for v in ['LEAP','LEAP1','TELR']}<=ids)
        self.assertIn('C-CRASH-grazing',ids)

    def test_input_claims_have_actual_receipts(self):
        p=analyze_inputs.derive();ops=[r['opcode'] for r in p['receipts']]
        self.assertEqual(ops.count(489),3);self.assertEqual(ops.count(124),2);self.assertIn(1455,ops)
        self.assertEqual(p['packer_probe']['observation']['output'],[7,None])

    def test_trace_verdict_retains_instability(self):
        p=analyze_traces.derive()
        self.assertTrue(p['verdict'].startswith('NO-GO'))
        self.assertFalse(p['pilots'][0]['event_names_stable'])
        self.assertTrue(all(len(v['casts'])==4 for v in p['pilots']))

    def test_native_repetition_and_no_approval_claim(self):
        oracle=json.loads((PHASE/'native_kit_oracle.json').read_text())
        self.assertEqual(oracle['native_sha256'],NATIVE)
        for capture in oracle['captures']:
            path=PHASE/capture['raw_path'];self.assertEqual(sha(path),capture['raw_sha256'])
            rows=capture['oracle']['cases'];n=capture['unique_cases']
            self.assertFalse(capture['oracle']['errors'])
            for a,b in zip(rows[:n],rows[n:]):self.assertEqual({k:v for k,v in a.items() if k!='repetition'},{k:v for k,v in b.items() if k!='repetition'})
        for r in json.loads((PHASE/'native_model_comparison.json').read_text())['cases']:
            self.assertFalse(r['owner_approved'])
            if r['proposed_class'] in ['GX','GB']:self.assertEqual(r['proposed_frame_bound'],0)

    def test_full_notification_inventory_retained(self):
        p=json.loads((PHASE/'notify_schema_typed.json').read_text())
        self.assertEqual(len(p['classes']),629);self.assertFalse(p['parse_failures'])
        for r in p['classes'].values():
            if r['scoped_reachable']:
                for arg in r['parameters']:self.assertNotEqual(arg['type'],'MessagePack-value')

    def test_historical_bytes_unchanged(self):
        entry=json.loads((PHASE/'implementation-entry.json').read_text())
        for name,h in entry['tracked'].items():
            if name not in ['HANDOFF.md','ROADMAP.md']:self.assertEqual(sha(ROOT/name),h,name)


if __name__=='__main__':unittest.main()
