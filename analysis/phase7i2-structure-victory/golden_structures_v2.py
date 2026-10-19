"""Owner-authorized 7I-2 correction seal (F1 pedestals, F2 661/662); v1 stays preserved.

Same 15 full-world scenarios and isolated-history proof as ``golden_structures.py``
(which still documents ``golden_structures_v1.json``). The append hook adds source checks
for the protection buff: each 661 immediately follows the 669 for the same unit and key,
each 662 immediately follows the 670 for the same unit and key. No frame is filtered.
"""
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import sys
from unittest.mock import patch

PHASE = Path(__file__).resolve().parent
ROOT = PHASE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(PHASE))
from preflight import module, sha

TARGET = PHASE / 'golden_structures_v2.json'
CIRCLES = ((-500, -500, 70, 1), (500, 500, 70, 2))


def replay():
    from server.combat_gateway.match_runtime import ALL, MatchRuntime
    from server.combat_gateway.building_entities import unit_ref
    from server.combat_gateway.tests.test_selection_accept import unpack
    from server.combat_gateway.tests.economy_oracle import Observation
    harness = module('i2_full_golden_v2', ROOT / 'analysis/phase7g2a-match-runtime/golden_replay.py')
    original = MatchRuntime._append
    counts = {}
    previous = {}

    def append(runtime, scope, name, frame):
        values = unpack(frame)
        last = previous.get(id(runtime))
        if name in ('NotifyAddImmune', 'NotifyDelImmune', 'NotifyUnitCure', 'NotifyQuanshuiStatus',
                    'NotifyAddBuff', 'NotifyDelBuff'):
            ref = values[0]
            assert ref.code == 43 and ref == unit_ref(int(ref.data)), (name, values)
            assert scope == ALL, (name, scope)
            guid = int(ref.data)
            if name == 'NotifyAddImmune':
                structures = runtime.combat.towers.structures
                wanted = structures.protected.get(guid, guid if guid in (41, 42) else None)
                assert wanted == values[1], (guid, wanted, values)
                assert values[2] == (102 if guid in (41, 42) else 104)
            elif name == 'NotifyAddBuff':
                assert last is not None and last[0] == 'NotifyAddImmune', (last, values)
                assert last[1][:3] == [ref, values[3], 104], (last, values)
                assert values == [ref, ref, 100036, values[3], 0, 0, 1, None, False, None, 661]
            elif name == 'NotifyDelBuff':
                assert last is not None and last[0] == 'NotifyDelImmune', (last, values)
                assert last[1][:2] == [ref, values[2]], (last, values)
                assert values == [ref, 100036, values[2], ref, 662]
            elif name == 'NotifyQuanshuiStatus':
                assert type(values[1]) is bool
                hero = runtime.combat.heroes[guid]
                if values[1]:
                    assert any(hero.faction == faction and (hero.x-x)**2+(hero.z-z)**2 < r*r
                               for x, z, r, faction in CIRCLES)
            elif name == 'NotifyUnitCure':
                hero = runtime.combat.heroes[guid]
                assert 0 <= values[1] <= hero.max_health and 0 <= values[2] <= hero.max_health*.1
            counts[name] = counts.get(name, 0)+1
        elif last is not None and last[0] == 'NotifyAddImmune' and last[1][2] == 104:
            raise AssertionError('protection immunity without its buff notice')
        previous[id(runtime)] = (name, values)
        return original(runtime, scope, name, frame)

    observation = Observation()
    with ExitStack() as stack:
        stack.enter_context(patch.object(MatchRuntime, '_append', append))
        observation.install(stack)
        traces = harness.run()
    assert len(traces) == 15
    return dict(phase='7I-2', correction='F1/F2 owner-authorized', scenarios=traces,
                source_notice_counts=counts, source_salary_phases=observation.phases)


def encoded():
    return (json.dumps(replay(), sort_keys=True, separators=(',', ':'))+'\n').encode()


def verify():
    data = encoded()
    if data != TARGET.read_bytes():
        raise ValueError('7I-2 v2 full-world successor stream changed')
    from server.combat_gateway.tower_combat import TowerCombat
    old = module('i2_h1_replay_v2', ROOT / 'analysis/phase7h1-hero-death-respawn/golden_hero_death.py')
    historical = json.loads((ROOT / 'analysis/phase7h1-hero-death-respawn/golden_candidate.json').read_text())
    current = {name: scenario() for name, scenario in old.SCENARIOS}
    if json.loads(json.dumps(current)) != historical['scenarios']:
        raise ValueError('unaffected 7H-1 hero traces changed')
    with patch.object(TowerCombat, 'start_objectives', return_value=None):
        prior = module('i2_g2b_compatibility_v2', ROOT / 'analysis/phase7g2b-economy-leveling/golden_rescoped.py')
        legacy = prior.encoded(prior.derive())
    if legacy != (ROOT / 'analysis/phase7g2b-economy-leveling/continuation/golden-candidate.json').read_bytes():
        raise ValueError('isolated historical runtime/economy bytes changed')
    record = json.loads(data)
    return dict(phase7i2_scenarios=15, phase7i2_seal='v2', phase7i2_sha256=hashlib.sha256(data).hexdigest(),
        phase7i2_v1_preserved_sha256=sha(PHASE / 'golden_structures_v1.json'),
        legacy_7g2b_mode='explicit isolated pre-structure fixture; not current production bytes',
        legacy_7g2b_sha256=hashlib.sha256(legacy).hexdigest(),
        phase7h1_scenarios=len(current), phase7h1_unchanged=True,
        source_notice_counts=record['source_notice_counts'])


if __name__ == '__main__':
    if TARGET.exists():
        raise ValueError('candidate already exists')
    data = encoded()
    if data != encoded():
        raise ValueError('successor streams are not deterministic')
    TARGET.write_bytes(data)
    print(json.dumps(dict(scenarios=15, sha256=sha(TARGET))))
