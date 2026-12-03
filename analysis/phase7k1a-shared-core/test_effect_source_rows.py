"""String-parent inheritance preserves cast/attack flags and false child overrides."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from compressed_effect_rows import expand_rows


class EffectRows(unittest.TestCase):
    def test_inherited_string_flags_empty_rows_aliases_and_layout_reuse(self):
        rows = dict(base=(('flag_cannot_cast_spell', 'flag_cannot_normal_attack'), (True, True)),
                    fear=('base', ('flag_cannot_move',), (True,)),
                    stun=('fear', ('flag_cannot_accept_move_cmd',), (True,)),
                    charm=('fear',), empty=(), alias=('empty',),
                    override=('base', ('flag_cannot_cast_spell',), (False,)),
                    reuse=('base', (False, True)))
        result = expand_rows(rows)
        self.assertEqual(result['stun'], dict(flag_cannot_cast_spell=True, flag_cannot_normal_attack=True,
                                            flag_cannot_move=True, flag_cannot_accept_move_cmd=True))
        self.assertEqual(result['charm'], result['fear'])
        self.assertEqual((result['empty'], result['alias']), ({}, {}))
        self.assertIs(result['override']['flag_cannot_cast_spell'], False)
        self.assertEqual(result['reuse'], dict(flag_cannot_cast_spell=False, flag_cannot_normal_attack=True))

    def test_missing_parent_cycle_and_layout_mismatch_refuse(self):
        for rows in (dict(a=('missing',)), dict(a=('b',), b=('a',)),
                     dict(a=(('field',), ())), dict(a=(42, ('field',), (1,)))):
            with self.subTest(rows=rows), self.assertRaises((ValueError, KeyError)):
                expand_rows(rows)


if __name__ == '__main__':
    unittest.main()
