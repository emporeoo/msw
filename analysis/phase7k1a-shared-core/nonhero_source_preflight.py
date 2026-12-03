"""Fingerprint the source functions used for non-hero damage, without executing them."""
import ast
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'phase7k0-kit-contract'))
import source

FUNCTIONS = {
    'gcore/action/damage_action.py': ('Action_DealDamage',),
    'gcore/systems/damage_system.py': ('DealDamage', 'DoModifyHealth', 'CalcTotalBonus',
        '_CalcBuildingRatio', 'CalcSelfADBonus', 'LimitDamage', '_SoldierMonsterDamageRatio',
        'DirectKill', 'CalcAttackerVamp', 'CalcVictimInherentShield', '_OnDamage'),
    'gcore/components/statistic_comp.py': ('statisticTakeDamage', 'statisticMakeDamage',
        '_statisticGetUnitRecordType', 'statisticSpellDamage'),
    'gcore/systems/building_system.py': ('_ModifyBuildingDefenseAttr', '_OnTownBeforeTakeDamage'),
}


def derive():
    result = {}
    for virtual, names in FUNCTIONS.items():
        text = source.text(virtual)
        lines = text.splitlines(keepends=True)
        tree = ast.parse(source.parsable(text))
        functions = {}
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef) and node.name in names:
                assert node.name not in functions
                body = ''.join(lines[node.lineno - 1:node.end_lineno]).encode('utf-8')
                functions[node.name] = dict(line=node.lineno, sha256=hashlib.sha256(body).hexdigest())
        assert set(functions) == set(names), virtual
        result[virtual] = dict(source=source.PINS[virtual], functions=functions)
    return dict(classification='CONFIRMED recovered client source references; dedicated-server parity UNKNOWN',
                sources=result, scenarios='NONHERO_DAMAGE_PLAN.md',
                unsupported='Monsters have no authoritative lifecycle or reward owner; refused')


if __name__ == '__main__':
    result = derive()
    target = HERE / 'nonhero_source_preflight.json'
    if '--check' in sys.argv:
        assert json.loads(target.read_text()) == result
        print('Non-hero source fingerprints match')
    else:
        with target.open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(result, indent=2) + '\n')
