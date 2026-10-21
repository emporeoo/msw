"""Promoted active/P4/base source view, restricted to data and AST reads."""
import ast
from functools import lru_cache
import re
import json

from phase import ROOT, PHASE, load, sha

UPSTREAM = ROOT / 'analysis/phase7k-eq2-master-investigation'
LOCK = json.loads((PHASE / 'source_lock.json').read_text())
for _name, _expected in LOCK['dependencies'].items():
    assert sha(ROOT / _name) == _expected, 'source dependency drift: ' + _name
view = load('k0_promoted_source_view', UPSTREAM / 'tools/srcview.py')
lit = view.lit
PINS = {}


def resolve(virtual):
    path, tier = view.resolve(virtual)
    if path:
        actual = dict(path=path.relative_to(ROOT).as_posix(), tier=tier, sha256=sha(path))
        assert virtual in LOCK['sources'], 'unlocked source: ' + virtual
        assert actual == LOCK['sources'][virtual], 'source drift: ' + virtual
        PINS[virtual] = actual
    return path, tier


def text(virtual):
    path, _ = resolve(virtual)
    if path is None:
        raise ValueError('missing source: ' + virtual)
    return lit.read_source_text(path)


def parsable(value):
    value = re.sub(r'^(\s*)(?:print|exec)\b(?!\s*\().*$', r'\1pass', value, flags=re.M)
    value = value.replace('@coroutine.async\n', '@coroutine.async_\n')
    return value


def validate_lambda(value):
    node = ast.parse(value, mode='eval').body
    if (not isinstance(node, ast.Lambda) or len(node.args.args) != 1 or node.args.defaults
            or node.args.vararg or node.args.kwarg or node.args.kwonlyargs or node.args.posonlyargs):
        raise ValueError('unknown lambda signature: ' + value)
    arg = node.args.args[0].arg
    allowed = (ast.Lambda, ast.arguments, ast.arg, ast.Constant, ast.Name, ast.Load,
               ast.BinOp, ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv,
               ast.UnaryOp, ast.USub, ast.UAdd)
    for part in ast.walk(node):
        if not isinstance(part, allowed) or (isinstance(part, ast.Name) and part.id != arg):
            raise ValueError('unknown lambda shape: ' + value)
        if isinstance(part,ast.Constant) and type(part.value) not in (int,float):
            raise ValueError('non-numeric lambda constant: ' + value)


def validate(value):
    if isinstance(value, dict):
        if '_error' in value or 'unparsed' in value or 'lambda_ref' in value:
            raise ValueError('unresolved data: ' + repr(value)[:200])
        if 'lambda' in value:
            validate_lambda(value['lambda'])
        for item in value.values():
            validate(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            validate(item)


@lru_cache(None)
def table(virtual):
    path, _ = resolve(virtual)
    tree = ast.parse(lit.read_source_text(path))
    consts = lit.load_consts(path)
    listing = consts.get('DataList')
    if listing is None:
        listing = consts.get('AnimSkDataProto')
    if listing is not None and isinstance(lit.resolve(listing,consts),ast.List):
        values=lit.literal(listing,consts)
        rows={v['id']:v for v in values}
        assert len(rows)==len(values), 'duplicate list-table key'
    elif listing is not None and isinstance(lit.resolve(listing, consts), ast.Dict):
        listing = lit.resolve(listing, consts)
        raw = {lit.literal(k,consts):v for k,v in zip(listing.keys,listing.values)}
        rows = {}
        for key,node in raw.items():
            resolved=lit.resolve(node,consts)
            if isinstance(resolved,ast.Tuple) and not resolved.elts:
                rows[key]={}
            elif isinstance(resolved,ast.Dict):
                rows[key]=lit.literal(node,consts)
            else:
                rows[key]=lit.expand(key,raw,consts)
                rows[key].pop('_names',None)
    else:
        raise ValueError('missing literal table: '+virtual)
    return rows


@lru_cache(None)
def merged(kind):
    rows = {}
    for virtual in sorted(set(view.BASE) | set(view.ACTIVE_MAP)):
        if re.fullmatch(r'game_data/\w*' + kind + r'\.py', virtual):
            for key, value in table(virtual).items():
                if key in rows:
                    raise ValueError('duplicate horizontal row: ' + repr(key))
                rows[key] = value
    return rows


def ints(value):
    if isinstance(value, bool):
        return
    if isinstance(value, int):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from ints(item)
    elif isinstance(value, (tuple, list)):
        for item in value:
            yield from ints(item)


def scalar(value, argument):
    """Interpret only validated arithmetic lambda ASTs, never Python eval/compile."""
    if not isinstance(value, dict) or set(value) != {'lambda'}:
        return value
    validate_lambda(value['lambda'])
    node = ast.parse(value['lambda'], mode='eval').body

    def read(n):
        if isinstance(n, ast.Constant):
            return n.value
        if isinstance(n, ast.Name):
            return argument
        if isinstance(n, ast.UnaryOp):
            return -read(n.operand) if isinstance(n.op, ast.USub) else read(n.operand)
        a, b = read(n.left), read(n.right)
        if isinstance(n.op, ast.Add):
            return a + b
        if isinstance(n.op, ast.Sub):
            return a - b
        if isinstance(n.op, ast.Mult):
            return a * b
        if isinstance(n.op, ast.FloorDiv) or (isinstance(a, int) and isinstance(b, int)):
            return a // b
        return a / b
    return read(node.body)
