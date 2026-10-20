"""Unfiltered EQ-1 runtime journals, numeric assertions and receiver-derived checks."""
from contextlib import ExitStack
import hashlib
import json
import sys
from unittest.mock import patch

from preflight import PHASE, ROOT, sha

sys.path.insert(0, str(PHASE / 'tests'))
from test_equipment_core import fixture, send
from server.combat_gateway.tests.test_selection_accept import unpack
from wire_oracle import validate


def replay():
    cases = {}
    with patch('time.time', return_value=1700000000), patch('time.time_ns', return_value=1700000000000000000):
        for name, operations in (
            ('attack_compose_sell', [(496, 1001), (496, 1004), (497, 0)]),
            ('hp_compose_sell', [(496, 1029), (496, 1030), (497, 0)]),
            ('armor_compose', [(496, 1027), (496, 1031)]),
            ('multi_component', [(496, 1029), (496, 1001), (496, 1011)]),
            ('full_duplicate_upgrade', [(496, 1001)] * 6 + [(496, 1027), (496, 1004)]),
        ):
            start, combat, session, hall = fixture()
            hero = combat.heroes[11]
            if name == 'hp_compose_sell':
                hero.health /= 2
            steps = []
            for index, (opcode, arg) in enumerate(operations, 1):
                result = send(start, session, hall, opcode, arg)
                start.runtime.advance_to(index * 1000 // 15)
                steps.append(dict(opcode=opcode, arg=arg, applied=result['applied'],
                    slots=combat.equipment.slots(11), gold=hero.gold, attack=hero.attack_damage,
                    armor=hero.armor, health=hero.health, max_health=hero.max_health))
            frames = []
            for tick, scope, label, frame in start.runtime.journal:
                values = unpack(frame)
                if values[-1] in (265, 261, 255):
                    validate(values)
                frames.append([tick, list(scope), label, frame.encode().hex()])
            # The journal is unfiltered, including structure notices and original sync traffic.
            assert frames and any(row[2] == 'NotifyModifyEquipment' for row in frames)
            cases[name] = dict(steps=steps, journal=frames,
                faction1=[frame.encode().hex() for _, frame in start.runtime.drain(0, 1, 11)[1]],
                faction2=[frame.encode().hex() for _, frame in start.runtime.drain(0, 2, 16)[1]])
            combat.close()
    return dict(phase='EQ-1', baseline_current_world_sha256=sha(
        ROOT / 'analysis/phase7i2-structure-victory/golden_structures_v2.json'), scenarios=cases)


def encoded():
    return (json.dumps(replay(), sort_keys=True, separators=(',', ':')) + '\n').encode()


def verify():
    current = encoded()
    if current != (PHASE / 'golden_equipment_v1.json').read_bytes():
        raise ValueError('EQ-1 equipment runtime golden changed')
    return dict(scenarios=5, sha256=hashlib.sha256(current).hexdigest(), filtered_frames=0)


if __name__ == '__main__':
    if len(sys.argv) == 2 and sys.argv[1] == '--record':
        target = PHASE / 'golden_equipment_v1.json'
        if target.exists():
            raise ValueError('golden already exists')
        target.write_bytes(encoded())
    else:
        print(json.dumps(verify()))
