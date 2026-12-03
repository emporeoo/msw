"""Pinned RNG API and original C consumer inventory, from AST/data only."""
import ast
import hashlib
import json
from pathlib import Path
import sys

from extract_core_data import EXTRA_SOURCES, source_module, sha
from review_source_sol2 import source

HERE = Path(__file__).resolve().parent
TARGET = HERE / 'random_acceptance_source_k1a.json'
CHECKLISTS = HERE.parent / 'phase7k0-kit-contract/checklists'
CONTENT = ('meiguoduizhang_spl2', 'meiguoduizhang_passive', 'common_lv_up',
    'home_speed_refresh', 'common_town_portal', 'return_end', 'summoner_shanxian',
    'summoner_zhiliao', 'common_close_atk', 'meiguoduizhang_shield_util')
SERVICES = ('damage_system', 'cure_system', 'select_system', 'spell_system',
            'sfx_system', 'buff_system')
API = {'RollChance': 'roll_chance', 'Choice': 'choice', 'Sample': 'sample',
       'Shuffle': 'shuffle', 'RandInt': 'randint', 'Uniform': 'uniform'}


def calls(body):
    tree = ast.parse(source.parsable(body))
    result = []
    for fn in ast.walk(tree):
        if not isinstance(fn, ast.FunctionDef):
            continue
        for node in ast.walk(fn):
            if isinstance(node, ast.Call) and 'random' in ast.unparse(node.func).lower():
                result.append(dict(function=fn.name, line=node.lineno, call=ast.unparse(node)))
    return result


def derive():
    virtual = 'gcore/systems/random_system.py'
    body = source.text(virtual)
    lines = body.splitlines()
    functions = {n.name: hashlib.sha256('\n'.join(lines[n.lineno-1:n.end_lineno]).encode()).hexdigest()
                 for n in ast.walk(ast.parse(source.parsable(body))) if isinstance(n, ast.FunctionDef)}
    assert set(functions) == set(API) | {'__init__', 'Release', 'seed'}
    inventory = {}
    for name in CONTENT:
        checklist = json.loads((CHECKLISTS / (name + '.json')).read_text())
        path = checklist['source']
        body = source.text(path)
        assert source.PINS[path]['sha256'] == checklist['source_sha256']
        inventory[path] = dict(calls=calls(body), checklist_sha256=sha(CHECKLISTS / (name + '.json')))
    for name in SERVICES:
        path = 'gcore/systems/' + name + '.py'
        inventory[path] = dict(calls=calls(source.text(path)))
    path = 'gcore/action/damage_action.py'
    inventory[path] = dict(calls=calls(source.text(path)))
    promoted = source_module()
    path, tier = promoted.view.resolve('lib/random.py')
    assert sha(path) == EXTRA_SOURCES['lib/random.py']
    runtime, runtime_pins = {}, {}
    for path in sorted((HERE.parents[1] / 'server/combat_gateway').glob('kit_*.py')):
        found = calls(path.read_text())
        if found:
            runtime[path.name] = found
            runtime_pins[path.name] = sha(path)
    return dict(classification='CONFIRMED source API/call census; original seed and dedicated-server parity UNKNOWN',
        source_functions=functions, api=API, content_and_services=inventory,
        source_pins={name: source.PINS[name] for name in [virtual, *inventory]},
        python2_random=dict(sha256=EXTRA_SOURCES['lib/random.py'], tier=tier),
        runtime_calls=runtime, runtime_pins=runtime_pins,
        lifecycle=dict(initialization='MatchRandom constructor fixes one replacement-server unsigned integer seed',
            seed='No reseed API exposed; existing core refuses a changed seed after attachment',
            Release='Core teardown stops owned consumers; standalone RNG invalidation is not implemented or claimed'),
        required_calls=dict(CalcSpellCrit='roll_chance: source pre-calculation critical helper',
            Action_DealCure='roll_chance: one shared roll using caster.crit plus extra_info.extra_crit',
            DealDamage='roll_chance: calculated damage per eligible victim',
            SelectOneTarget='Choice exists; RANDOM selector remains gated and is not used by the ten C content scripts',
            _CheckCanDodge='Source helper remains unported/refused, not a completed C damage branch',
            DamageIsDodge='Direct module random.random is autocard-only; autocard is outside the accepted Phase7 map'))


if __name__ == '__main__':
    rendered = json.dumps(derive(), sort_keys=True, indent=2) + '\n'
    if '--check' in sys.argv:
        assert TARGET.read_text() == rendered
    else:
        with TARGET.open('x', encoding='utf-8') as stream:
            stream.write(rendered)
    print('RNG API, ten original C checklists and seven action/service consumer inventories reproduced')
