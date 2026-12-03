"""Pin source addition merging and the basic-attack magic building/siege branch."""
import hashlib
import json
from pathlib import Path
import sys

from review_source_sol2 import functions, source
from extract_core_data import enum

TARGET = Path(__file__).with_suffix('.json')


def derive():
    virtual = 'gcore/action/damage_action.py'
    bodies = functions(virtual, ('Action_AdditionDamage', '_CalcNormalAttackMagicDamage'))
    subtypes = enum(source.text('both/consts.py'), 'EUnitSubtype')
    assert 'attacker.abt_power * 0.4' in bodies['_CalcNormalAttackMagicDamage']
    assert 'if dmg_type == event_dmg_type or is_force_merge:' in bodies['Action_AdditionDamage']
    return dict(classification='CONFIRMED source addition action and normal attack magic consumer',
        source=source.PINS[virtual], functions={name: hashlib.sha256(body.encode()).hexdigest()
            for name, body in bodies.items()},
        soldier_subtypes={key: subtypes[key] for key in ('SOLDIER_SUPER', 'SOLDIER_TANK')},
        rules=['Addition calculation uses subtype ADDITION, bypassing pre-defense trigger callbacks',
               'Same type or force merge appends the limited resolved damage to extra_damage_list',
               'Different type modifies health independently, preserving source Spell',
               'extra_info reaches health observers, but source does not forward it to DealDamage',
               'Normal attacks add40% AP magic only to buildings or super/tank soldiers'])


if __name__ == '__main__':
    value = derive()
    if '--check' in sys.argv:
        assert value == json.loads(TARGET.read_text())
    else:
        with TARGET.open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(value, indent=2) + '\n')
    print('Source addition and attack magic contracts verified')
