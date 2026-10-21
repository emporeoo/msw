"""Notification names emitted by the kit/equipment engine vs. opcodes the committed gateway emits."""
import json, re, subprocess, sys
from collections import defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import srcview as s

ENGINE_PREFIX = ('gcore/action/', 'gcore/systems/', 'gcore/components/', 'gcore/entities/', 'gcore/bases/',
                 'gcore/events/', 'gcore/buff_codes/', 'gcore/system_components/', 'gcore/spells/')
CALL = re.compile(r"\.(Notify(?:All|One|Faction|Server|Others|Watch|AllExcept|OneByActor)\w*)\(\s*'(\w+)'")


def opcode_table():
    t = s.text('both/opcode.py')
    pairs = re.findall(r"^\s*'?(\w+)'?\s*[:=]\s*(\d+)", t, re.M)
    return {n: int(v) for n, v in pairs if n.startswith('Notify')}


def committed_opcodes():
    files = subprocess.run(['git', 'ls-tree', '-r', '--name-only', 'HEAD', 'server/combat_gateway'],
                           capture_output=True, text=True, cwd=s.ROOT, check=True).stdout.split()
    used = set()
    for f in files:
        if not f.endswith(('.py', '.json')) or '/tests/' in f:
            continue
        body = subprocess.run(['git', 'show', 'HEAD:' + f], capture_output=True, text=True, cwd=s.ROOT,
                              encoding='utf-8', errors='replace').stdout
        used.update(int(x) for x in re.findall(r'\b([1-9]\d{2,3})\b', body))
    return used


def main():
    users = defaultdict(set)
    kinds = defaultdict(set)
    for v in sorted(set(s.BASE) | set(s.ACTIVE_MAP)):
        if not v.startswith(ENGINE_PREFIX):
            continue
        t = s.text(v)
        if t is None:
            continue
        for kind, name in CALL.findall(t):
            users[name].add(v)
            kinds[name].add(kind)
    ops = opcode_table()
    have = committed_opcodes()
    rows = {}
    for name, vs in sorted(users.items()):
        op = ops.get(name)
        rows[name] = dict(opcode=op, kinds=sorted(kinds[name]), modules=len(vs),
                          spell_scripts=sum(1 for x in vs if x.startswith('gcore/spells/')),
                          example=sorted(vs)[:3], number_present_in_committed_gateway=op in have if op else None)
    (s.DATA / 'notify_inventory.json').write_text(json.dumps(rows, indent=1), encoding='utf-8')
    print(len(rows), 'notify names;', sum(1 for r in rows.values() if r['opcode']), 'with opcode')


if __name__ == '__main__':
    main()
