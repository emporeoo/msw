"""Read only primary-lane literals from the audited active hero table."""
import ast
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]


if __name__ == '__main__':
    row = next(r for r in json.loads((OUT / 'source_evidence.json').read_text()) if r['stem'] == 'e4d49ebc')
    tree = ast.parse((ROOT / row['source_path']).read_text(encoding='utf8'))
    constants = {}
    for node in tree.body:
        if not isinstance(node, ast.Assign) or not isinstance(node.targets[0], ast.Name):
            continue
        try:
            constants[node.targets[0].id] = ast.literal_eval(node.value)
        except (ValueError, TypeError):
            pass
        if node.targets[0].id == 'DataList':
            data = node.value
    rows = {ast.literal_eval(k): v for k, v in zip(data.keys, data.values)}
    catalogue = json.loads((ROOT / 'server/combat_gateway/hero_catalogue.json').read_text())
    lines = {}
    for hero in catalogue['select_hero_pool']:
        member = rows[hero]
        node = next(v for k, v in zip(member.keys, member.values) if ast.literal_eval(k) == 'line')
        lines[hero] = constants[node.id] if isinstance(node, ast.Name) else ast.literal_eval(node)
    target = ROOT / 'server/combat_gateway/hero_lines.json'
    encoded = json.dumps(lines, indent=2) + '\n'
    if target.exists():
        assert json.loads(target.read_text()) == json.loads(encoded), 'installed hero lane data changed'
    else:
        target.write_text(encoded)
    print('Verified', len(lines), 'hero lane entries without evaluating game code or stat lambdas')
