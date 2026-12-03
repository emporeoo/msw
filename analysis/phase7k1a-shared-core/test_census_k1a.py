"""The source FX/statistics census stays complete and reproduces."""
import importlib.util
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1]))

spec = importlib.util.spec_from_file_location('k1a_census', HERE / 'census_fx_statistics.py')
census = importlib.util.module_from_spec(spec)
spec.loader.exec_module(census)


class Census(unittest.TestCase):
    def test_every_source_statistic_has_an_explicit_disposition(self):
        names = set(census.statistic_names())
        declared = set(census.PORTED) | {n for group in census.UNPORTED.values() for n in group}
        self.assertEqual(sorted(names - declared), [])
        self.assertEqual(sorted(declared - names), [])
        self.assertEqual(len(census.PORTED), 21)
        self.assertEqual(sum(len(group) for group in census.UNPORTED.values()), 52)

    def test_every_hit_fx_site_is_accounted_for(self):
        sites = census.fx_sites()
        self.assertEqual([name for name, _ in sites],
                         ['_DamageHitSfx', 'Action_DealCure', 'Action_AddCardRage',
                          'Action_ReduceResource'])

    def test_only_two_loaded_buff_rows_still_refuse(self):
        # 100111 (immune_effect) and 100114 (is_damping) are the sole remaining refusals
        # reachable from the loaded C content; both need contracts this milestone lacks.
        self.assertEqual(census.refused_loaded_buffs(),
                         [(100111, ['immune_effect']), (100114, ['is_damping'])])

    def test_no_loaded_content_applies_the_refused_rows(self):
        # Exact buff_id matching: the rows exist only because the extractor selects by id
        # range, so no accepted spell or buff can reach the refusal today.
        from server.combat_gateway import kit_core
        refused = {buff_id for buff_id, _ in census.refused_loaded_buffs()}

        def applied(proto):
            found = set()
            if isinstance(proto.get('buff_id'), int):
                found.add(proto['buff_id'])
            for row in proto.get('damage') or ():
                if isinstance(row.get('buff_id'), int):
                    found.add(row['buff_id'])
            for entry in proto.get('buff') or ():
                if isinstance(entry, int):
                    found.add(entry)
            return found

        self.assertEqual([sid for sid, p in kit_core.SPELLS.items() if applied(p) & refused], [])
        self.assertEqual([bid for bid, p in kit_core.BUFFS.items() if applied(p) & refused], [])


    def test_attribute_amount_hook_refusal_is_unreachable_from_loaded_content(self):
        # No loaded buff carries both ``attr`` and ``max_amount > 1``, so the
        # ``attribute buff amount callbacks are not ported`` refusal cannot fire today.
        self.assertEqual(census.attr_amount_hook_rows(), [])


if __name__ == '__main__':
    unittest.main()
