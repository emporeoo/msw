"""Active-source view and restricted literal table reader for the 7K/EQ-2 investigation.

Recovered client Python is read as text and parsed with ``ast`` only; nothing recovered is
imported, executed or eval'd. Resolution order for a virtual path:
  1. installed 3.23.1327 updater overlay, decoded as data into ``private/active-source``;
  2. P4 folded-constant repaired base source (``dump/script-decoder/p4-folded-constants-v1``);
  3. published base recovery ``recovered-client/original/py``.
"""
import ast
import hashlib
import importlib.util
import json
from pathlib import Path

PHASE = Path(__file__).resolve().parents[1]
ROOT = PHASE.parents[1]
DATA = PHASE / 'data'
ACTIVE = PHASE / 'private' / 'active-source'
P4 = ROOT / 'dump/script-decoder/p4-folded-constants-v1/original/py'

_spec = importlib.util.spec_from_file_location('lit', ROOT / 'analysis/phase7i1-tower-combat/extract_tower_data.py')
lit = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lit)  # project-owned helper, not recovered code


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _index():
    base = json.loads((PHASE / 'private' / 'virtual_index.json').read_text(encoding='utf-8'))
    sel = json.loads((DATA / 'active_overlay_selection.json').read_text(encoding='utf-8'))
    active = {}
    for row in sel:
        d = ACTIVE / row['entry']
        files = [p for p in d.glob('*.py')]
        if files:
            active[row['virtual']] = files[0]
    return base, active


BASE, ACTIVE_MAP = _index()


def resolve(virtual):
    """Return (path, tier) for a virtual source path."""
    if virtual in ACTIVE_MAP:
        return ACTIVE_MAP[virtual], 'active-1327'
    rec = BASE.get(virtual)
    if rec is None:
        return None, None
    stem = Path(rec['py']).name
    if (P4 / stem).exists():
        return P4 / stem, 'base-p4'
    return ROOT / rec['py'], 'base'


def text(virtual):
    path, _ = resolve(virtual)
    return lit.read_source_text(path) if path else None


def _plain(node, consts):
    try:
        return lit.literal(node, consts)
    except ValueError:
        return {'unparsed': ast.unparse(node)[:200]}


def table(virtual):
    """Return {id: proto-dict} for a ``DataList`` data module, with inheritance expanded."""
    path, tier = resolve(virtual)
    consts = lit.load_consts(path)
    tree = ast.parse(lit.read_source_text(path))
    listing = None
    for node in tree.body:
        if (isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id == 'DataList' and isinstance(node.value, ast.Dict)):
            listing = node.value
    if listing is None:
        raise ValueError('DataList not found: ' + virtual)
    raw = {lit.literal(k, consts): v for k, v in zip(listing.keys, listing.values)}
    out = {}
    for key, node in raw.items():
        row = lit.resolve(node, consts)
        if isinstance(row, ast.Dict):
            out[key] = {lit.literal(k, consts): _plain(v, consts) for k, v in zip(row.keys, row.values)}
        else:
            try:
                p = lit.expand(key, raw, consts)
                p.pop('_names', None)
                out[key] = p
            except Exception as exc:  # recorded, never guessed
                out[key] = {'_error': str(exc)[:200]}
    return out, str(path.relative_to(ROOT)), tier, sha(path)
