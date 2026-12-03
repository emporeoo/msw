"""Read the source control/immunity dependency as pinned literals and function hashes."""
import ast
import hashlib
import json
from pathlib import Path
import re
import sys

from review_source_sol2 import functions, source
from compressed_effect_rows import expand_rows
from extract_core_data import clean, EXTRA_SOURCES, enum

TARGET = Path(__file__).resolve().parents[2] / 'server/combat_gateway/kit_effect_data.json'
PRIORITY_SHA = '71ed3a48eee0c10fdc9f879459e66e5e8a975fb1f6328b5e012f07683c15921c'
NAMES = {
    'gcore/systems/cmd_system.py': ('_ConvertChargeSpell', '_ProcCastChargeSpell',
        '_ProcCastParallelSpell', '_CacheCommand', '_CheckSpellBreakSpell', '_ConvertSpell', '_ProcSpellCommand'),
    'gcore/systems/spell_system.py': ('StartCastSpell', 'StartMainCast', 'CancelPreCast',
        'EndPreCast', '_StartSpellCharge', 'ForceBreakSpell', 'BreakSpell', 'ExChangeCurParallel',
        'PromoteParallelSpell', 'SyncParallelToCurSpell', 'NotifyChargeTimeLeft', 'NotifyChargeOffsetTime',
        'CommandCastSpell'),
    'gcore/components/spell_comp.py': ('spellInitTargetTypeSelf', '_InitSpellById'),
    'gcore/systems/unit_system.py': ('KillUnit',),
    'gcore/systems/buff_system.py': ('ApplyBuffEffects', 'ApplyBuffEffect', 'DelBuffEffect',
        'DoAddEffectAction', 'DoDelEffectAction', 'CheckCanAddBuff', 'DispelDebuffByEffectName',
        '_AddEffectAction_Silence', '_DelEffectAction_Silence', '_CheckPriorityOnEffectApply'),
    'gcore/components/buff_comp.py': ('buffAddEffect', 'buffDelEffect', 'buffHasEffect',
        'buffGetLongestEffectByName'),
    'gcore/components/immune_comp.py': ('immuneAdd', 'immuneDel', '_RefreshImmuneData'),
    'gcore/systems/immune_system.py': ('AddImmune', 'DelImmune'),
    'gcore/components/statistic_comp.py': ('statisticMakeEffect', 'statisticTakeEffect',
        'statisticHeroEnterCombatStatus', '_enterCombatStatusOnGuaji'),
    'gcore/components/anim_comp.py': ('UpdateLeaveCombatAnim', 'RemoveLeaveCombatAnim'),
}


def derive():
    tables, inputs = {}, {}
    for name, expected in (('ImmuneTmplProto', EXTRA_SOURCES['game_data/ImmuneTmplProto.py']),
                           ('StatePriorityProto', PRIORITY_SHA)):
        virtual = 'game_data/' + name + '.py'
        path, tier = source.view.resolve(virtual)
        assert hashlib.sha256(path.read_bytes()).hexdigest() == expected
        assignments = source.lit.load_consts(path)
        tables[name] = expand_rows(source.lit.literal(assignments['DataList'], assignments))
        source.validate(tables[name])
        inputs[virtual] = dict(path=path.relative_to(source.ROOT).as_posix(), tier=tier, sha256=expected)
    buffs = source.merged('BuffProto')
    selected = {str(key): clean(buffs[key]) for key in (126, 1011064, 905350011)}
    assert all(row['effect'] == [{'name': 'silence'}] for key, row in selected.items() if key != '126')
    assert selected['126']['effect'] == [{'name': 'guide'}]
    tree = ast.parse(source.parsable(source.text('gcore/systems/buff_system.py')))
    handler_names = {node.name for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)}
    assert not handler_names.intersection({'_AddEffectAction_Guide', '_DelEffectAction_Guide'})
    records = {}
    for virtual, names in NAMES.items():
        records[virtual] = dict(source=None, functions={
            name: hashlib.sha256(body.encode()).hexdigest()
            for name, body in functions(virtual, names).items()})
        records[virtual]['source'] = source.PINS[virtual]
    return dict(classification='CONFIRMED source data; bounded control/immunity port, no native or live approval',
        buffs=selected, templates={str(key): tables['ImmuneTmplProto'][key] for key in (1, 21, 56)},
        priority={'silence': tables['StatePriorityProto']['silence']},
        charge_types=enum(source.text('both/consts.py'), 'EChargeType'),
        sources=inputs, functions=records,
        buff_sources={key: source.PINS[key] for key in sorted(source.PINS)
                      if re.fullmatch(r'game_data/\w*BuffProto\.py', key)})


if __name__ == '__main__':
    data = (json.dumps(derive(), sort_keys=True, indent=1) + '\n').encode()
    if '--check' in sys.argv:
        assert TARGET.read_bytes() == data
    else:
        with TARGET.open('xb') as stream:
            stream.write(data)
    print('Source control/immunity literals and functions verified')
