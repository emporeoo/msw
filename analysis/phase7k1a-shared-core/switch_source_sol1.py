"""Extract flags for source default QWER switching and neutral timed return."""
import ast
import hashlib
import json
from pathlib import Path
import sys

from extract_core_data import source_module, sha

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TARGET = HERE / 'switch_source_sol1_v3.json'
PRODUCTION = ROOT / 'server/combat_gateway/kit_switch_data.json'
FIELDS = ('share_cd', 'switch_gcd', 'cancel_switch_time', 'is_reset_cd_on_switch_done')


def derive():
    source = source_module()
    functions = {}
    for virtual, names in {
        'gcore/components/spell_comp.py': ('spellSwitchSlot', '_spellSwitchBack', 'spellGetSwitchIndex', 'spellHasSwitched'),
        'gcore/systems/spell_system.py': ('SwitchSpell', '_WaitForCancelSwitch', 'CancelSwitch', 'ClearPassiveSpell'),
        'gcore/components/unit_comp.py': ('unitReleaseForDeath', 'unitInitForBorn'),
        'gcore/components/event_comp.py': ('eventPublish',),
        'gcore/components/yield_comp.py': ('YieldTime', 'onAddYieldTimer', 'onRemoveYieldTimer', 'SetTimeRate'),
    }.items():
        text = source.text(virtual)
        lines = text.splitlines()
        found = {node.name: hashlib.sha256('\n'.join(lines[node.lineno - 1:node.end_lineno]).encode()).hexdigest()
                 for node in ast.walk(ast.parse(source.parsable(text)))
                 if isinstance(node, ast.FunctionDef) and node.name in names}
        assert set(found) == set(names)
        functions[virtual] = found
    rows = source.merged('SpellProto')
    roster = ROOT / 'server/combat_gateway/roster_learning_data.json'
    core = ROOT / 'server/combat_gateway/kit_core_data.json'
    ids = set(json.loads(roster.read_text())['spells']) | set(json.loads(core.read_text())['spells'])
    flags = {sid: {key: rows[int(sid)][key] for key in FIELDS if key in rows[int(sid)]} for sid in sorted(ids)}
    flags = {sid: row for sid, row in flags.items() if row}
    assert all(type(value) in (int, float, bool) for row in flags.values() for value in row.values())
    schema = ROOT / 'analysis/phase7k0-kit-contract/notify_schema_typed.json'
    notify = json.loads(schema.read_text())['classes']['NotifyUISwitchSpell']
    assert [p['name'] for p in notify['parameters']] == ['unit', 'spell_slot', 'switch_spell_id', 'distance', 'cancel_switch_time', 'cooldown']
    return dict(classification='CONFIRMED source default QWER switch/return; no passive cast or attack switching',
                functions=functions, source_pins=source.PINS, spells=flags,
                opcode=notify['opcode'], schema_sha256=sha(schema), notify=notify,
                inputs={str(p.relative_to(ROOT)): sha(p) for p in (roster, core)},
                boundary='Default one-step and source auto-return on neutral unit clock; custom override/depth APIs remain absent')


if __name__ == '__main__':
    value = derive()
    public = (json.dumps(value, sort_keys=True, indent=1) + '\n').encode()
    runtime = (json.dumps({key: value[key] for key in ('spells', 'opcode')}, sort_keys=True, indent=1) + '\n').encode()
    if '--check' in sys.argv:
        assert TARGET.read_bytes() == public and PRODUCTION.read_bytes() == runtime
    else:
        for path, data in ((TARGET, public), (PRODUCTION, runtime)):
            if path.exists():
                assert path.read_bytes() == data
            else:
                with path.open('xb') as stream:
                    stream.write(data)
    print('Default QWER switch flags and source contracts reproduced')
