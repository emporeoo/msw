"""Join literal match tables without importing or executing game code."""
import ast
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]


def literals(path):
    values = {}

    def read(node):
        if isinstance(node, ast.Name):
            return values[node.id]
        if isinstance(node, ast.Tuple):
            return tuple(read(n) for n in node.elts)
        if isinstance(node, ast.List):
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


def table(stem):
    evidence = json.loads((OUT / 'source_evidence.json').read_text())
    row = next(r for r in evidence if r['stem'] == stem)
    data = literals(ROOT / row['source_path'])
    return {key: expanded(data, key) for key in data}


def expanded(data, key):
    # Shared-row tables encode rows as dicts or (base, keys, values) tuples.
    value = data[key]
    if isinstance(value, dict):
        return value.copy()
    result = expanded(data, value[0]) if len(value) in (1, 3) else {}
    if len(value) > 1:
        result.update(zip(value[-2], value[-1]))
    return result


if __name__ == '__main__':
    ui, groups = table('a6048cb6'), table('6a144e68')
    match_ids, match_types = table('054d4d1a'), table('9f0ba8b7')
    modes = []
    for mode_id, row in sorted(ui.items()):
        group = groups.get(row.get('group_id'), {})
        match = match_ids.get(row.get('match_id'), {})
        kind = match_types.get(match.get('match_type'), {})
        modes.append(dict(mode_id=mode_id, name=row.get('name'), match_id=row.get('match_id'),
            group_id=row.get('group_id'), faction_count=group.get('faction_count'),
            faction_size=group.get('faction_size'),
            match_name=match.get('name'), match_type=match.get('match_type'),
            map=match.get('map_id', match.get('map')), is_rank=match.get('is_rank', False),
            need_match=kind.get('need_match', True), need_confirm=kind.get('need_confirm', True),
            match_row_keys=sorted(match), ui_row_keys=sorted(row)))
    def plain(value):
        if isinstance(value, dict):
            return {str(k): plain(v) for k, v in value.items()}
        if isinstance(value, (list, tuple)):
            return [plain(v) for v in value]
        return value

    (OUT / 'private').mkdir(exist_ok=True)
    (OUT / 'private/mode_join.json').write_text(json.dumps(plain(dict(modes=modes,
        match_types=match_types, match_ids=match_ids, groups=groups)), indent=1) + '\n')
    for m in modes:
        print({k: v for k, v in m.items() if not k.endswith('_keys')})
