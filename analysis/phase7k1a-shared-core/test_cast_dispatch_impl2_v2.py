"""Preserve the original dispatcher suite; correct only failed-check cast initialization."""
import hashlib
from pathlib import Path
import unittest

import test_cast_dispatch_impl2 as original

ORIGINAL = Path(original.__file__)
ORIGINAL_SHA = 'cac9ce7b50d119d7edce0e3e98c08704a09cc6e26f65d581f5abc29ff6b7332a'
assert hashlib.sha256(ORIGINAL.read_bytes()).hexdigest() == ORIGINAL_SHA


class CastDispatchV2(original.CastDispatch):
    def test_source_recall_check_refuses_drive_or_server_model_height(self):
        seen = []
        self.core.event_subscribe(11, 'check', 'ON_SPELL_CHECK_FAILED', 0,
            lambda cb, target, args: seen.append(args['event_spell']))
        for field in ('drive_move', 'server_model_height'):
            setattr(self.hero, field, 1)
            before = self.hero.mana, len(self.combat.events)
            self.assertEqual(self.core.command(11, 'common10000', None), 'spell_check_failed')
            self.assertEqual((self.hero.mana, len(self.combat.events)), before)
            self.assertIsNone(self.kit.cur_spell)
            setattr(self.hero, field, 0)
        self.assertEqual([spell.spell_id for spell in seen], [10000, 10000])
        self.assertTrue(all(spell.guid > 0 for spell in seen))
        self.assertNotEqual(seen[0].guid, seen[1].guid)
        self.start()


if __name__ == '__main__':
    unittest.main()
