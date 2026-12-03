"""Read named functions through the existing pinned source view, without execution."""
import ast
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'phase7k0-kit-contract'))
import source


def functions(virtual, names):
    value = source.text(virtual)
    lines = value.splitlines()
    tree = ast.parse(source.parsable(value))
    found = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name in names:
            found[node.name] = '\n'.join(lines[node.lineno - 1:node.end_lineno])
    assert set(found) == set(names), set(names) - set(found)
    return found


if __name__ == '__main__':
    for name, body in functions(sys.argv[1], sys.argv[2:]).items():
        print(body)
