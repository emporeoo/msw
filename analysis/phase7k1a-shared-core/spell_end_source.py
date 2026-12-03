"""Fingerprint the source functions used for spell end/channel callbacks, without executing them."""
import ast
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'phase7k0-kit-contract'))
import source

FUNCTIONS = {
    'gcore/systems/spell_system.py': ('SpellEnd', 'BreakChannel'),
    'gcore/spells/common_town_portal.py': ('SpellChannelBreak',),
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
    return dict(classification='CONFIRMED recovered client source references; dedicated-server parity UNKNOWN',
                sources=result, scenarios='SPELL_END_CALLBACK_CONTRACT_SOL1.md',
                unsupported='Animation-time break cooldowns and PRE_CAST remain unported')


if __name__ == '__main__':
    result = derive()
    target = HERE / 'spell_end_source.json'
    if '--check' in sys.argv:
        assert json.loads(target.read_text()) == result
        print('Spell end source fingerprints match')
    else:
        with target.open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(result, indent=2) + '\n')
