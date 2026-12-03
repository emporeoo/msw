"""Pin casting-immunity dependencies and threshold branches through AST/data reads."""
import ast
import hashlib
import json
from pathlib import Path
import sys
import textwrap

from compressed_effect_rows import expand_rows
from extract_core_data import EXTRA_SOURCES
from review_source_sol2 import functions, source

HERE = Path(__file__).resolve().parent
TARGET = HERE / 'cast_immunity_inventory_sol1.json'
NAMES = {
    'gcore/systems/immune_system.py': ('AddImmune', 'DelImmune'),
    'gcore/components/immune_comp.py': ('immuneAdd', 'immuneDel', '_MergeImmuneData',
                                     '_RefreshImmuneData', 'immuneLevel1', 'immuneLevel2', 'immuneLevel3'),
    'gcore/systems/buff_system.py': ('CheckCanAddBuff', 'ApplyBuffEffects', 'ApplyBuffEffect',
                                    'DoAddEffectAction', 'DoDelEffectAction',
                                    'RefreshActiveEffectByPriority', '_GetActiveEffectByPriority'),
    'gcore/components/buff_comp.py': ('buffHasEffect', 'buffGetLongestEffectByName'),
    'gcore/systems/spell_system.py': ('StartCastSpell', 'StartMainCast', 'SpellEnd',
                                     '_StartSpellCharge', 'CancelPreCast', 'EndPreCast'),
}


def derive():
    bodies, records = {}, {}
    for virtual, names in NAMES.items():
        found = functions(virtual, names)
        bodies.update(found)
        records[virtual] = dict(source=source.PINS[virtual], functions={
            name: hashlib.sha256(body.encode()).hexdigest() for name, body in found.items()})
    tree = ast.parse(textwrap.dedent(bodies['ApplyBuffEffects']))
    branch = next(node.test for node in ast.walk(tree) if isinstance(node, ast.If)
                  and 'immuneLevel1' in ast.unparse(node.test))
    assert isinstance(branch, ast.BoolOp) and isinstance(branch.op, ast.Or) and len(branch.values) == 2
    assert isinstance(branch.values[0], ast.BoolOp) and isinstance(branch.values[0].op, ast.And)
    assert ast.unparse(branch.values[1].func) == 'gdata.FindProtoById'
    assert ast.literal_eval(branch.values[1].args[0]) == 'StatePriorityProto'
    for name, threshold in (('CheckCanAddBuff', 'immuneLevel3'), ('DoAddEffectAction', 'immuneLevel2')):
        tree = ast.parse(textwrap.dedent(bodies[name]))
        checks = [node.func.attr for node in ast.walk(tree) if isinstance(node, ast.Call)
                  and isinstance(node.func, ast.Attribute) and node.func.attr.startswith('immuneLevel')]
        assert checks and set(checks) == {threshold}
    virtual = 'game_data/ImmuneTmplProto.py'
    path, tier = source.view.resolve(virtual)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    assert digest == EXTRA_SOURCES[virtual]
    assignments = source.lit.load_consts(path)
    templates = expand_rows(source.lit.literal(assignments['DataList'], assignments))
    source.validate(templates)
    default = templates[1]
    assert 'buff' not in default and all(value == 1 for key, value in default.items() if not key.startswith('_'))
    return dict(classification='CONFIRMED pinned source dependency inventory; implementation remains open',
                source_functions=records, default_template=default,
                template_source=dict(path=path.relative_to(HERE.parents[1]).as_posix(), tier=tier, sha256=digest),
                interruption_condition=ast.unparse(branch),
                rules=dict(level1='Control-effect spell interruption guard, with explicit break_spell override',
                           level2='DoAddEffectAction suppression and ON_IMMUNE_EFFECT publication',
                           level3='Dispellable debuff rejection/visibility and transition dispels',
                           duration='Associated buff lifetime only; membership removed by source spell lifecycle'),
                implementation_started=False, live_enabled=False,
                open_dependencies=['Cast pre/main/end/parallel ownership', 'Actual control-buff/effect consumers',
                                   'Native speed/force-move consumers when selected by the template'])


if __name__ == '__main__':
    value = derive()
    if '--check' in sys.argv:
        assert json.loads(TARGET.read_text()) == value
    else:
        with TARGET.open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(value, indent=2) + '\n')
    print('Casting-immunity source thresholds verified; lifecycle implementation remains open')
