"""Extract literal availability data without importing or executing game code."""
import ast
import hashlib
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]


def literals(path):
    values = {}

    def read(node):
        if isinstance(node, ast.Name):
            return values[node.id]
        if isinstance(node, (ast.Tuple, ast.List)):
            return [read(n) for n in node.elts]
        if isinstance(node, ast.Dict):
            return {read(k): read(v) for k, v in zip(node.keys, node.values)}
        return ast.literal_eval(node)

    for statement in ast.parse(path.read_text(encoding='utf8')).body:
        if isinstance(statement, ast.Assign) and len(statement.targets) == 1:
            target = statement.targets[0]
            if isinstance(target, ast.Name):
                values[target.id] = read(statement.value)
    return values['DataList']


if __name__ == '__main__':
    evidence = json.loads((OUT / 'source_evidence.json').read_text())
    row = next(r for r in evidence if r['stem'] == 'cb8790bc')
    source = ROOT / row['source_path']
    heroes = literals(source)['openhero']['heroes']
    assert len(heroes) == len(set(heroes)) and all(type(n) is int for n in heroes)
    result = dict(open_heroes=heroes, source_blob_sha256=row['blob_sha256'],
        source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
        source='installed 3.23.1327 game_data/OpenHeroProto.py: openhero.heroes',
        ownership_granted=False)
    target = ROOT / 'server/dev_gateway/practice_catalogue.json'
    target.write_text(json.dumps(result, indent=2) + '\n')
    print('Extracted', len(heroes), 'source-defined public hero IDs; no ownership')
