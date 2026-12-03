"""Derive roster slot/upgrade metadata as pinned data; no hero script execution."""
import ast
import hashlib
import json
from pathlib import Path
import sys

from extract_roster import source_module, TARGET as ROSTER

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TARGET = HERE / 'learning_sol1.json'
PRODUCTION = ROOT / 'server/combat_gateway/roster_learning_data.json'
FIELDS = ('need_lv', 'next_learn_spell', 'switch_id', 'spell_type', 'active', 'code',
          'distance', 'cooldown_amount', 'amount_time', 'cooldown', 'can_cd_reduce', 'mutex')


def derive():
    source = source_module()
    roster = json.loads(ROSTER.read_text())
    spells = source.merged('SpellProto')
    slots = {hid: {slot: row['spell_id'] for slot, row in hero['spells'].items()
                   if slot.startswith('spl')} for hid, hero in roster['heroes'].items()}
    pending = [sid for hero in slots.values() for sid in hero.values()]
    rows = {}
    while pending:
        sid = pending.pop()
        if str(sid) in rows:
            continue
        proto = spells[sid]
        row = {key: proto[key] for key in FIELDS if key in proto}
        assert all(type(value) in (int, float, bool, str, type(None)) for value in row.values()), sid
        rows[str(sid)] = row
        pending.extend(proto[key] for key in ('next_learn_spell', 'switch_id') if proto.get(key))
    virtual = 'gcore/components/spell_comp.py'
    text = source.text(virtual)
    lines = text.splitlines()
    names = ('spellUpgrade', '_spellLearnSwitchSpell', '_spellUpgradeSwitchSpell')
    functions = {node.name: hashlib.sha256('\n'.join(lines[node.lineno - 1:node.end_lineno]).encode()).hexdigest()
                 for node in ast.walk(ast.parse(source.parsable(text)))
                 if isinstance(node, ast.FunctionDef) and node.name in names}
    assert set(functions) == set(names)
    return dict(classification='CONFIRMED source slot/upgrade metadata; not cast or passive activation',
                heroes=slots, spells=rows, functions=functions, source_pins=source.PINS,
                roster_sha256=hashlib.sha256(ROSTER.read_bytes()).hexdigest(),
                boundary='Learning only; new spell metadata must never authorize a cast')


if __name__ == '__main__':
    value = derive()
    public = (json.dumps(value, sort_keys=True, indent=1) + '\n').encode()
    runtime = (json.dumps({key: value[key] for key in ('heroes', 'spells')}, sort_keys=True, indent=1) + '\n').encode()
    if '--check' in sys.argv:
        assert TARGET.read_bytes() == public and PRODUCTION.read_bytes() == runtime
    else:
        with TARGET.open('xb') as stream:
            stream.write(public)
        with PRODUCTION.open('xb') as stream:
            stream.write(runtime)
    print('All91 learning graphs and', len(value['spells']), 'reachable rows match pinned source')
