"""Map each ``CombineCreateHitFx`` call site to its enclosing source function."""
import ast
import sys
from pathlib import Path

sys.path.insert(0, str(Path('analysis/phase7k1a-shared-core').resolve()))
from review_source_sol2 import source

body = source.text('gcore/action/damage_action.py')
tree = ast.parse(source.parsable(body))
lines = body.splitlines()
for node in ast.walk(tree):
    if not isinstance(node, ast.FunctionDef):
        continue
    for child in ast.walk(node):
        if (isinstance(child, ast.Call) and 'CombineCreateHitFx' in ast.unparse(child.func)):
            print(node.name, 'line', child.lineno)
            for n in range(node.lineno - 1, min(node.lineno + 3, len(lines))):
                print('   sig:', lines[n].strip()[:150])
            print('   ctx:', lines[child.lineno - 2].strip()[:150])
