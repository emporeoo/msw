"""Run exactly the C modules selected by the current assignment runner."""
import ast
import importlib.util
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))


def suite():
    tree = ast.parse((ROOT / 'analysis/phase7-autonomous-foundations/run_tests.py').read_text())
    run = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'run')
    node = next(n for n in run.body if isinstance(n, ast.Assign)
                and any(isinstance(t, ast.Name) and t.id == 'kit_suite' for t in n.targets))
    names = ast.literal_eval(node.value.args[0].generators[0].iter)
    result = unittest.TestSuite()
    for name in names:
        spec = importlib.util.spec_from_file_location('focused_' + name, HERE / (name + '.py'))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        result.addTests(unittest.defaultTestLoader.loadTestsFromModule(module))
    return result


if __name__ == '__main__':
    result = unittest.TextTestRunner(verbosity=1).run(suite())
    print(json.dumps(dict(run=result.testsRun, failures=len(result.failures), errors=len(result.errors),
                          skips=len(result.skipped))))
    raise SystemExit(0 if result.wasSuccessful() and not result.skipped else 1)
