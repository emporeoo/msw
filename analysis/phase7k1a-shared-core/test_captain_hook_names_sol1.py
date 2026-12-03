"""The required Captain passive uses source string events outside ECbEvent."""
import ast
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from review_source_sol2 import source
from test_kit_core_v2 import match


class CaptainHookNames(unittest.TestCase):
    def test_source_custom_shield_events_dispatch_and_unsubscribe(self):
        text = source.text('gcore/spells/meiguoduizhang_shield_util.py')
        tree = ast.parse(source.parsable(text))
        events = {node.targets[0].id: ast.literal_eval(node.value) for node in tree.body
                  if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
                  and node.targets[0].id in ('EVENT_ON_SHIELD_GO', 'EVENT_ON_SHIELD_BACK')}
        self.assertEqual(set(events), {'EVENT_ON_SHIELD_GO', 'EVENT_ON_SHIELD_BACK'})
        combat, _ = match()
        try:
            core, calls = combat.kits, []
            for name, event in events.items():
                core.event_subscribe(11, 7, event, 0,
                                     lambda cb, unit, args: calls.append((cb.event, unit.guid)))
                core.publish(11, event)
                self.assertEqual(calls[-1], (event, 11))
                core.event_unsubscribe(11, event, 7)
                core.publish(11, event)
            self.assertEqual(calls, [(event, 11) for event in events.values()])
            self.assertFalse(core.heroes[11].hooks)
        finally:
            combat.close()


if __name__ == '__main__':
    unittest.main()
