"""Guarded successor: source hit-FX flush order (``sfx_system.UpdateFrame_NotifyCreateHitFx``).

Source (``sfx_system.py:51-59``) returns immediately when ``combine_hit_fx_dict`` is
empty, so the coexistence list is published only in a frame that also publishes a dict
row; until then it stays buffered. The original ``test_hit_fx_k1a.py`` asserted that a
coexistence-only buffer publishes its own frame, which contradicts the pinned source.
This successor keeps every other inherited case byte-identically and replaces only that
one with the source behaviour. Independent-review correction (REVIEW_DEEPSEEK_K1A.md, F1).
"""
import hashlib
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1]))
import test_hit_fx_k1a as original
from server.combat_gateway.kit_core import SPELLS

assert hashlib.sha256((HERE / 'test_hit_fx_k1a.py').read_bytes()).hexdigest() == \
    'c0afbe1b980c063f32a18e8842cd2ccd852a421847ff5314fb3d4894de521ff6'


class HitFx(original.HitFx):
    # Supersedes the inherited case: a coexistence-only buffer does not publish.
    test_coexistence_rows_append_and_publish_in_a_second_frame = None

    def coexisting(self, **kwargs):
        rows = [dict(SPELLS[100101]['hit_sfx'][0]), dict(SPELLS[100101]['hit_sfx'][1])]
        rows[1]['is_coexistence'] = True
        with patch.dict(SPELLS[100101], hit_sfx=rows):
            self.hit(**kwargs)

    def test_coexistence_only_rows_stay_buffered_without_a_dict_row(self):
        self.coexisting(fx_proto_index=1)
        self.assertEqual(self.combat.hit_fx, [(11, 12, 100101, 1)])
        self.assertEqual(self.combat.hit_fx_by_target, {})
        mark = len(self.combat.events)
        self.combat.flush_hit_fx()
        self.assertEqual(original.frames(self.combat, mark, 'NotifyCombineCreateFxTypeHit'), [])
        self.assertEqual(self.combat.hit_fx, [(11, 12, 100101, 1)])

    def test_buffered_list_publishes_after_the_dict_frame_once_a_dict_row_exists(self):
        self.coexisting(fx_proto_index=1)
        self.combat.flush_hit_fx()
        self.hit(fx_proto_index=0)
        mark = len(self.combat.events)
        self.combat.flush_hit_fx()
        rows = original.frames(self.combat, mark, 'NotifyCombineCreateFxTypeHit')
        self.assertEqual(len(rows), 2)
        self.assertEqual((self.combat.hit_fx, self.combat.hit_fx_by_target), ([], {}))
        # Dict frame first, then the carried coexistence list.
        from server.combat_gateway.hero_select import notify_frame
        self.assertEqual(rows, [notify_frame([(11, 12, 100101, 0)], 58),
                                notify_frame([(11, 12, 100101, 1)], 58)])


if __name__ == '__main__':
    unittest.main()
