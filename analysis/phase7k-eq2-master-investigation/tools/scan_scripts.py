"""Static text scan of action primitives and spell scripts (no recovered code executed)."""
import json, re, sys
from collections import Counter
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import srcview as s

NATIVE = re.compile(r'\b(mapper\w*|mapper_module|genv\.mapper|core_env\.mapper|\.mapper\b)\.?(\w+)?')


def actions():
    out = {}
    for m in sorted(k for k in s.BASE if k.startswith('gcore/action/')):
        t = s.text(m)
        parts = re.split(r'^def ', t, flags=re.M)
        for body in parts[1:]:
            name = body.split('(', 1)[0]
            calls_native = sorted(set(x for x in re.findall(r'mapper\w*\.(\w+)\(', body)))
            sys_calls = sorted(set(re.findall(r'(\w+_system)\.(\w+)\(', body)))
            out[name] = dict(module=m, lines=body.count('\n'), native=calls_native,
                             systems=['%s.%s' % x for x in sys_calls][:30])
    return out


def scripts(action_names):
    out = {}
    for v in sorted(k for k in set(s.BASE) | set(s.ACTIVE_MAP) if k.startswith('gcore/spells/') and k.endswith('.py')):
        path, tier = s.resolve(v)
        t = s.text(v)
        used = Counter(re.findall(r'\b(Action_\w+)\(', t))
        known = {k: n for k, n in used.items() if k in action_names}
        events = sorted(set(re.findall(r'\b(ON_\w+|EEvent\w*\.\w+)', t)))
        imports = sorted(set(re.findall(r'^(?:from|import) ([\w.]+)', t, re.M)))
        out[v[len('gcore/spells/'):-3]] = dict(
            tier=tier, sha256=s.sha(path), lines=t.count('\n'),
            actions=dict(sorted(known.items())), unknown_actions=sorted(set(used) - set(known)),
            events=events, imports=imports,
            defs=sorted(set(re.findall(r'^\s*def (\w+)', t, re.M))),
            native_direct=sorted(set(re.findall(r'mapper\w*\.(\w+)\(', t))))
    return out


def main():
    a = actions()
    sc = scripts(set(a))
    (s.DATA / 'action_primitives.json').write_text(json.dumps(a, indent=1, sort_keys=True), encoding='utf-8')
    (s.DATA / 'spell_scripts.json').write_text(json.dumps(sc, indent=1, sort_keys=True), encoding='utf-8')
    print(len(a), len(sc))


if __name__ == '__main__':
    main()
