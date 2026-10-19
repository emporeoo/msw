"""Counterfactual contract impact, in memory only. Never changes production or tests."""
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

PHASE = Path(__file__).resolve().parent
ROOT = PHASE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(PHASE))
from preflight import module, sha


def main():
    prior = ROOT / 'analysis/phase7i1-tower-combat'
    fixture = module('i2_impact_fixture', prior / 'fixture.py')
    from server.combat_gateway.tower_combat import TowerCombat
    engine, _ = fixture.full_match()
    before = {guid: engine.towers.damage_reduce(guid, 0) for guid in engine.towers.spells}
    original = TowerCombat._start_tower

    def source_map_modifier(self, guid, record, now):
        spell = original(self, guid, record, now)
        if record['faction'] == 1:
            spell.protection.append((0.2, None))
        return spell

    log = io.StringIO()
    with patch.object(TowerCombat, '_start_tower', source_map_modifier):
        engine, _ = fixture.full_match()
        after = {guid: engine.towers.damage_reduce(guid, 0) for guid in engine.towers.spells}
        suite = unittest.defaultTestLoader.loadTestsFromName(
            'server.combat_gateway.tests.test_phase7i1_tower')
        result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
        golden = module('i2_impact_golden', prior / 'golden_tower.py').encoded()
    output = PHASE / 'map-spell-impact.json'
    if output.exists():
        raise ValueError('impact record already exists')
    record = dict(kind='counterfactual source modifier, not deployed or an acceptance run',
        modifier=dict(faction=1, buff_id=100161, attribute='damage_reduce',
                      operation='pctr', value=0.2, permanent=True),
        production_files_modified=False, historical_tests_modified=False,
        tests_run=result.testsRun, failures=[t.id() for t, _ in result.failures],
        errors=[t.id() for t, _ in result.errors], skipped=[t.id() for t, _ in result.skipped],
        golden_tower_v2_equal=golden == (prior / 'golden_tower_v2.json').read_bytes(),
        baseline_golden_sha256=sha(prior / 'golden_tower_v2.json'),
        tower_reduction=[dict(guid=g, faction=engine.towers._record(g)['faction'],
                             baseline=before[g], with_map_spell=after[g]) for g in sorted(before)])
    output.write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
    private = PHASE / 'private'
    private.mkdir(exist_ok=True)
    (private / 'map-spell-counterfactual.txt').write_text(log.getvalue(), encoding='utf-8')
    print(json.dumps({k: record[k] for k in ('tests_run', 'failures', 'errors',
                                           'golden_tower_v2_equal')}, indent=2))


if __name__ == '__main__':
    main()
