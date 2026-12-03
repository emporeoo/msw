"""Fingerprint the source functions used for buff groups, inheritance and server code registry, without executing them."""
import ast
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'phase7k0-kit-contract'))
import source

FUNCTIONS = {
    'gcore/systems/buff_system.py': ('AddBuffFromProto', 'ResetBuffDuration', 'CallAllBuffCodeFunc'),
    'gcore/components/buff_comp.py': ('buffAddBuff', 'buffDelBuff'),
    'gcore/entities/buff.py': ('Buff.GetLeftDurationList', 'Buff.GetExpire'),
}



def derive():
    result = {}
    for virtual, names in FUNCTIONS.items():
        text = source.text(virtual)
        lines = text.splitlines(keepends=True)
        tree = ast.parse(source.parsable(text))
        functions = {}
        for name in names:
            owner, _, method = name.rpartition('.')
            containers = [n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == owner] if owner else [tree]
            nodes = [n for container in containers for n in ast.walk(container)
                     if isinstance(n, ast.FunctionDef) and n.name == (method if owner else name)]
            assert len(nodes) == 1, name
            node = nodes[0]
            body = ''.join(lines[node.lineno - 1:node.end_lineno]).encode('utf-8')
            functions[name] = dict(line=node.lineno, sha256=hashlib.sha256(body).hexdigest())
        assert set(functions) == set(names), virtual
        result[virtual] = dict(source=source.PINS[virtual], functions=functions)
    tree = ast.parse(source.parsable(source.text('gcore/systems/buff_system.py')))
    registry = next(n.value for n in tree.body if isinstance(n, ast.Assign)
                    and any(isinstance(target, ast.Name) and target.id == 'ALL_BUFF_COMPS_DICT'
                            for target in n.targets))
    assert isinstance(registry, ast.Dict)
    handlers = sorted(ast.literal_eval(key) for key in registry.keys)
    assert handlers == ['anim_hack', 'buff_spell', 'model']
    return dict(classification='CONFIRMED recovered client source references; dedicated-server parity UNKNOWN',
                server_buff_code_handlers=handlers, sources=result, scenarios='BUFF_GROUP_CONTRACT_SOL1.md',
                unsupported='Same-id is_reset_timer=False replacement and scaled clocks remain refused')


if __name__ == '__main__':
    result = derive()
    target = HERE / 'buff_group_source.json'
    if '--check' in sys.argv:
        assert json.loads(target.read_text()) == result
        print('Buff group source fingerprints match')
    else:
        with target.open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(result, indent=2) + '\n')
