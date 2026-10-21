"""Source-derived notify schema: RunNotify signature, defaults and custom pack hooks per notify class.

Parsed with ``ast`` from recovered text only (active overlay first); nothing is executed.
"""
import ast
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import srcview as s  # noqa: E402


def opcodes():
    t = s.text('both/opcode.py')
    return {n: int(v) for n, v in re.findall(r'^\s*(Notify\w+)\s*=\s*(\d+)', t, re.M)}


PY2_STATEMENT = re.compile(r'^(\s*)(print|exec)\b(?!\s*\()(.*)$', re.M)


def py3_parsable(text):
    """Neutralise Python-2-only statements for *parsing* (signatures only; bodies are not used)."""
    text = PY2_STATEMENT.sub(lambda m: m.group(1) + 'pass', text)
    return text.replace('@coroutine.async\n', '@coroutine.async_\n')


def main():
    ops = opcodes()
    out, failures = {}, []
    for v in sorted(k for k in set(s.BASE) | set(s.ACTIVE_MAP) if k.startswith('gcore/notifys/')):
        path, tier = s.resolve(v)
        try:
            tree = ast.parse(py3_parsable(s.text(v)))
        except SyntaxError as exc:
            failures.append(dict(module=v, error=str(exc)[:120]))
            continue
        for node in tree.body:
            if not isinstance(node, ast.ClassDef) or not node.name.startswith('Notify'):
                continue
            methods = {f.name: f for f in node.body if isinstance(f, ast.FunctionDef)}
            run = methods.get('RunNotify')
            sig = None
            if run is not None:
                a = run.args
                names = [x.arg for x in a.args]
                defaults = [ast.unparse(d) for d in a.defaults]
                sig = dict(args=names, defaults=dict(zip(names[len(names) - len(defaults):], defaults)),
                           varargs=bool(a.vararg))
            attrs = {}
            for st in node.body:
                if isinstance(st, ast.Assign) and isinstance(st.targets[0], ast.Name):
                    try:
                        attrs[st.targets[0].id] = ast.literal_eval(st.value)
                    except ValueError:
                        attrs[st.targets[0].id] = ast.unparse(st.value)[:60]
            out[node.name] = dict(module=v, tier=tier, opcode=ops.get(node.name), signature=sig,
                                  custom_pack='PackParms' in methods, custom_unpack='UnpackParms' in methods,
                                  pre_notify='PreNotify' in methods, attrs=attrs)
    res = dict(classes=out, parse_failures=failures, opcode_names=len(ops))
    (s.DATA / 'notify_schema.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
    n = len(out)
    print(n, 'notify classes;', sum(1 for x in out.values() if x['custom_pack']), 'custom PackParms;',
          sum(1 for x in out.values() if x['opcode']), 'with opcode;', len(failures), 'parse failures;',
          len(ops), 'opcode names')


if __name__ == '__main__':
    main()
