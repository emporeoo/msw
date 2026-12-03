"""Checkpoint C successor of test_successors.py (unchanged, superseded only by this file).

Only test_actual_current_guard differs: current names may also be declared C paths.
"""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import successors
import golden_successors


class SuccessorTests(unittest.TestCase):
    def check_rejected(self,files):
        entry=json.loads((HERE/'entry.json').read_text())
        document=dict(baseline_head=entry['head'],checkpoint='B',
                      authorization='Owner Autonomous Development Assignment 1',files=files)
        target=HERE/'production_successors.json'
        original_read,original_exists=Path.read_text,Path.exists
        with patch.object(Path,'exists',lambda path:True if path==target else original_exists(path)), \
             patch.object(Path,'read_text',lambda path,*args,**kwargs:json.dumps(document) if path==target else original_read(path,*args,**kwargs)):
            with self.assertRaises(AssertionError):
                successors.current()

    def test_actual_current_guard(self):
        for name in successors.current():
            self.assertIn(name,successors.B_PATHS|successors.B_ADDED|successors.c_paths())

    def test_test_source_cannot_be_a_production_successor(self):
        self.check_rejected({'server/combat_gateway/tests/test_phase7i1_tower.py':{}})

    def test_changed_original_hash_is_rejected(self):
        self.check_rejected({'server/combat_gateway/tower_combat.py':dict(
            reason='tower scaling',original_sha256='wrong',resulting_sha256='wrong')})

    def test_unmanifested_added_production_is_rejected(self):
        original=successors.subprocess.check_output
        original_exists=Path.exists
        target=HERE/'production_successors.json'
        def output(args,**kwargs):
            if args[:2]==['git','ls-files']:
                return 'server/combat_gateway/tower_levels.py\n'
            return original(args,**kwargs)
        with patch.object(successors.subprocess,'check_output',side_effect=output), \
             patch.object(Path,'exists',lambda path:False if path==target else original_exists(path)):
            with self.assertRaisesRegex(AssertionError,'unmanifested added production'):
                successors.current()

    def test_golden_companions_keep_original_seals(self):
        for kind in golden_successors.SOURCES:
            module = golden_successors.load(kind)
            seal, replay = golden_successors.companion(kind, module)
            self.assertNotEqual(seal.parent, HERE)
            self.assertEqual(replay.parent, HERE)

    def test_golden_unapproved_input_change_is_rejected(self):
        module = golden_successors.load('wave')
        actual = module.inputs()
        actual['server/combat_gateway/collision.py'] = 'unauthorized'
        with patch.object(module, 'inputs', return_value=actual):
            with self.assertRaises(AssertionError):
                golden_successors.companion('wave', module)

    def test_golden_input_removal_is_rejected(self):
        module = golden_successors.load('continuous')
        actual = module.inputs()
        actual.pop('server/combat_gateway/collision.py')
        with patch.object(module, 'inputs', return_value=actual):
            with self.assertRaisesRegex(AssertionError, 'golden input removed'):
                golden_successors.companion('continuous', module)


if __name__=='__main__':
    unittest.main()
