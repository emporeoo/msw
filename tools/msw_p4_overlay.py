"""P4 corrected-source overlay: regenerate recovered sources and verify list/set literals.

Recovered bytecode is read as data and decompiled; nothing recovered is imported or executed.
Published sources under recovered-client/ are only read. The overlay and per-site values are
written to an ignored directory; --manifest writes a value-free hash/provenance record.

    python tools/msw_p4_overlay.py run --out dump/script-decoder/p4-folded-constants-v1
    python tools/msw_p4_overlay.py summarize --out dump/script-decoder/p4-folded-constants-v1 \
        --manifest analysis/research/hero-training-equipment-feasibility/p4-repair/overlay_manifest.json
"""

import argparse
from collections import Counter
from contextlib import nullcontext
import ast
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import time
from unittest.mock import patch

from msw_batch import fingerprint, write_json
from msw_marshal27 import Marshal27, CodeRecord

ROOT = Path(__file__).resolve().parents[1]
PUBLISHED = ROOT / 'recovered-client'
VERSION = 'p4-folded-constants-v1'
LOADS = {100: 'C', 101: 'V', 116: 'V', 124: 'V'}
BUILDS = {103: 'LIST', 104: 'SET'}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def text(value):
    return value.decode('latin-1') if isinstance(value, bytes) else str(value)


def inventory():
    """Original/revival manifest pairs and distinct active-updater pairs."""
    specs = []
    for corpus in ('original', 'revival'):
        manifest = json.loads((PUBLISHED / (corpus + '_manifest.json')).read_text(encoding='utf8'))
        for blob, entry in sorted(manifest['inputs'].items()):
            if not entry.get('pyc'):
                continue
            specs.append(dict(corpus=corpus, id=blob[:-4], virtual=entry['virtual_filename'],
                              pyc=str(PUBLISHED / entry['pyc']), pyc_sha256=entry['sha256']['pyc'],
                              py=str(PUBLISHED / entry['py']) if entry.get('py') else None,
                              py_sha256=entry['sha256'].get('py'), relative=entry.get('py')))
    seen = {}
    candidates = [(p, next(iter(sorted((PUBLISHED / 'runtime-3.23.1327' / p.parent.name).glob('*.py'))), None))
                  for p in sorted(ROOT.glob('analysis/runtime-alignment/decoder_artifacts/*/normalized.pyc'))]
    candidates += [(p, next(iter(sorted(p.parent.glob('*.py'))), None))
                   for p in sorted(ROOT.glob('analysis/*/private/active-source/*/normalized.pyc'))]
    for pyc, py in candidates:
        key = (sha(pyc.read_bytes()), sha(py.read_bytes()) if py else None)
        if key in seen:
            seen[key]['copies'].append(str(pyc.relative_to(ROOT)))
            continue
        spec = dict(corpus='active', id='%s-%s' % (pyc.parent.name, key[0][:12]), virtual=py.name if py else None,
                    pyc=str(pyc), pyc_sha256=key[0], py=str(py) if py else None, py_sha256=key[1],
                    relative='active/%s-%s.py' % (pyc.parent.name, key[0][:12]), copies=[str(pyc.relative_to(ROOT))])
        seen[key] = spec
        specs.append(spec)
    return specs


def walk(code, path=''):
    path += '/' + text(code.co_name)
    yield path, code
    for const in code.co_consts:
        if isinstance(const, CodeRecord):
            yield from walk(const, path)


def bytecode_sites(payload):
    """Every BUILD_LIST/BUILD_SET fed directly by plain loads, with operand values."""
    from msw_normalize import instructions
    sites = []
    for path, code in walk(Marshal27(payload).read()):
        rows = list(instructions(code.co_code))
        for k, ins in enumerate(rows):
            if ins.opcode not in BUILDS or not ins.arg or k < ins.arg:
                continue
            loaded = rows[k - ins.arg:k]
            if not all(r.opcode in LOADS for r in loaded):
                continue
            elems = []
            for r in loaded:
                if r.opcode == 100:
                    value = code.co_consts[r.arg]
                    if isinstance(value, CodeRecord):
                        break
                    elems.append(('C', r.arg, value))
                else:
                    elems.append(('V', text((code.co_varnames if r.opcode == 124 else code.co_names)[r.arg])))
            else:
                folded = ins.arg >= 5 and any(e[0] == 'C' for e in elems)
                sites.append(dict(code=path, offset=ins.start, build=BUILDS[ins.opcode], elems=elems, folded=folded))
    return sites


def norm_value(value):
    if isinstance(value, bool) or value is None:
        return ('k', repr(value))
    if isinstance(value, float):
        return ('f', value.hex() if value == value else 'nan')
    if isinstance(value, int):
        return ('i', value)
    if isinstance(value, complex):
        return ('c', repr(value))
    if isinstance(value, bytes):
        return ('s', value.decode('latin-1'))
    if isinstance(value, str):
        return ('s', value)
    if isinstance(value, (tuple, frozenset)):
        return ('t', tuple(norm_value(v) for v in value))
    return ('?', repr(value))


def site_key(site, indices=False):
    out = []
    for elem in site['elems']:
        if elem[0] == 'V':
            out.append(('k', elem[1]) if elem[1] in ('True', 'False', 'None') else ('V', elem[1]))
        else:
            out.append(('i', elem[1]) if indices else norm_value(elem[2]))
    return (site['build'], tuple(out))


class Literals:
    """Collection literals of Python 2 source text, parsed (never executed) with fissix."""

    def __init__(self, cache):
        import fissix
        fissix.CACHE_DIR = cache
        from fissix import pygram, pytree
        from fissix.pgen2 import driver, token
        from fissix.refactor import _detect_future_features
        self.pygram, self.pytree, self.driver, self.token = pygram, pytree, driver, token
        self.future = _detect_future_features
        self.syms = pygram.python_symbols
        self.comps = tuple(getattr(self.syms, n) for n in ('comp_for', 'old_comp_for', 'list_for',
                           'comp_iter', 'list_iter') if hasattr(self.syms, n))

    def number(self, value):
        value = value.rstrip('lL')
        if value[-1] in 'jJ':
            return ('c', repr(complex(value)))
        if any(c in value for c in '.eE') and not value.lower().startswith('0x'):
            return ('f', float(value).hex())
        if len(value) > 1 and value[0] == '0' and value[1] not in 'xXoObB':
            return ('i', int(value, 8))
        return ('i', int(value, 0))

    def string(self, leaves):
        out = ''
        for leaf in leaves:
            body = leaf.value.strip()
            prefix = ''
            while body[0] in 'uUbBrR':
                prefix, body = prefix + body[0].lower(), body[1:]
            literal = ('r' if 'r' in prefix else '') + body
            if 'u' in prefix:
                out += ast.literal_eval(literal)
            elif not literal.isascii():
                # uncompyle6 prints UTF-8 byte strings as their decoded characters.
                out += ast.literal_eval(literal).encode('utf8').decode('latin-1')
            else:
                # A Python 2 byte string: ASCII source text with escapes for every other byte.
                out += ast.literal_eval('b' + literal).decode('latin-1')
        return ('s', out)

    def node(self, n):
        t, s = self.token, self.syms
        if isinstance(n, self.pytree.Leaf):
            if n.type == t.NUMBER:
                return self.number(n.value)
            if n.type == t.STRING:
                return self.string([n])
            if n.type == t.NAME:
                return ('k', n.value) if n.value in ('True', 'False', 'None') else ('V', n.value)
            return ('?', str(n).strip())
        if n.type == s.factor and len(n.children) == 2 and n.children[0].type == t.MINUS:
            inner = self.node(n.children[1])
            if inner[0] in ('i', 'f'):
                return (inner[0], -inner[1] if inner[0] == 'i' else (-float.fromhex(inner[1])).hex())
        if n.type == s.atom:
            ch = n.children
            if all(isinstance(c, self.pytree.Leaf) and c.type == t.STRING for c in ch):
                return self.string(ch)
            if ch[0].type == t.LPAR:
                if len(ch) == 2:
                    return ('t', ())
                inner = ch[1]
                if inner.type == s.testlist_gexp and not any(c.type in self.comps for c in inner.children):
                    return ('t', tuple(self.node(c) for c in inner.children if c.type != t.COMMA))
                return self.node(inner)
        if n.type == s.power and str(n).strip() in ("float('inf')", "float('-inf')", "float('nan')"):
            return ('f', {'inf': float('inf').hex(), '-inf': float('-inf').hex(), 'nan': 'nan'}[str(n).strip()[7:-2]])
        return ('?', str(n).strip())

    def collect(self, source):
        g = (self.pygram.python_grammar_no_print_statement if 'print_function' in self.future(source)
             else self.pygram.python_grammar)
        tree = self.driver.Driver(g, convert=self.pytree.convert).parse_string(source + '\n')
        t, s = self.token, self.syms
        found = Counter()
        for n in tree.pre_order():
            ch = n.children if n.type == s.atom else None
            if not ch or len(ch) == 2 or not isinstance(ch[0], self.pytree.Leaf):
                continue
            kind = {t.LSQB: 'LIST', t.LBRACE: 'SET'}.get(ch[0].type)
            inner = ch[1]
            if kind is None or (kind == 'SET' and inner.type == s.dictsetmaker
                                and any(c.type == t.COLON for c in inner.children)):
                continue
            if inner.type in (s.listmaker, s.dictsetmaker):
                if any(c.type in self.comps for c in inner.children):
                    continue
                elems = [c for c in inner.children if c.type != t.COMMA]
            else:
                elems = [inner]
            try:
                found[(kind, tuple(self.node(e) for e in elems))] += 1
            except (ValueError, SyntaxError, IndexError):
                continue
        return found


def classify(sites, found):
    """Per site: match, index rendering (P4 defect) or unexplained; multiplicity-checked."""
    need = Counter(site_key(s) for s in sites)
    rows = []
    for s in sites:
        good, bad = site_key(s), site_key(s, indices=True)
        if found[good] >= need[good]:
            rows.append('match')
        elif s['folded'] and bad != good and found[bad]:
            rows.append('index_rendering')
        else:
            rows.append('unexplained')
    return rows


TOKEN = re.compile(r'''(?x)\s*(?:
    (?P<s>[uUbB]?[rR]?(?:\'\'\'(?:\\.|[^\\])*?\'\'\'|"""(?:\\.|[^\\])*?"""|'(?:\\.|[^\\'\n])*'|"(?:\\.|[^\\"\n])*"))
  | (?P<n>(?:0[xX][0-9a-fA-F]+|\d+\.?\d*(?:[eE][-+]?\d+)?|\.\d+(?:[eE][-+]?\d+)?)[lLjJ]?)
  | (?P<w>[A-Za-z_]\w*)
  | (?P<o>\*\*=?|//=?|>>=?|<<=?|[-+*/%&|^=<>!]=|<>|->|\.\.\.|[^\s]))''')


def tokens(source):
    return [(m.lastgroup, m.group(m.lastgroup)) for m in TOKEN.finditer(source)]


def token_changes(old, new):
    """(changed literal runs, unexpected) in linear time and memory.

    A P4 correction only replaces element literals, so with literals masked every name,
    keyword, operator and bracket must be identical in order. Literal runs between those
    skeleton tokens are then compared pairwise. unexpected is 1 if the skeletons differ.
    """
    literal = lambda tok: tok[0] in ('s', 'n') or tok[1] in (',', '-', '(', ')', 'None', 'True', 'False')

    def split(source):
        skeleton, runs, run = [], [], []
        for tok in tokens(source):
            if literal(tok):
                run.append(tok)
            else:
                skeleton.append(tok)
                runs.append(tuple(run))
                run = []
        runs.append(tuple(run))
        return skeleton, runs

    (a, a_runs), (b, b_runs) = split(old), split(new)
    if a != b:
        return None, 1
    return sum(x != y for x, y in zip(a_runs, b_runs)), 0


def comparable(source):
    """Drop only the host-interpreter header line and CRLF publication line endings."""
    lines = source.replace('\r\n', '\n').split('\n')
    return '\n'.join(l for i, l in enumerate(lines) if not (i < 4 and l.startswith('# Decompiled from: ')))


def verify(spec, out):
    from msw_script_decoder import decompile_payload, validate_source
    import msw_decompiler
    started = time.time()
    data = Path(spec['pyc']).read_bytes()
    row = dict(spec, version=VERSION, decoder_fingerprint=fingerprint())
    row['pyc_integrity'] = sha(data) == spec['pyc_sha256']
    published = Path(spec['py']).read_bytes() if spec['py'] else None
    row['published_integrity'] = published is not None and sha(published) == spec['py_sha256']
    if not row['pyc_integrity'] or not row['published_integrity']:
        return dict(row, status='integrity_or_missing_source')
    published = comparable(published.decode('utf8'))
    sites = bytecode_sites(data[8:])
    row['sites'] = len(sites)
    row['folded_sites'] = sum(s['folded'] for s in sites)
    cache = out / '.grammar-cache'
    literals = Literals(cache)
    before = classify(sites, literals.collect(published))
    row['before'] = Counter(before)
    try:
        generated, _ = decompile_payload(data[8:], cache)
        validate_source(generated, cache)
        new = comparable(generated)
    except Exception as error:
        return dict(row, status='decompile_failed', error=repr(error)[:400])
    after = classify(sites, literals.collect(new))
    row['after'] = Counter(after)
    row['source_sha256'] = sha(new.encode('utf8'))
    if row['folded_sites']:
        with patch.object(msw_decompiler, 'folded_constants', nullcontext):
            old, _ = decompile_payload(data[8:], cache)
        row['old_reproduces_published'] = comparable(old) == published
        row['regions'], row['unexpected_regions'] = token_changes(published, new)
    else:
        row['old_reproduces_published'] = new == published
        row['regions'], row['unexpected_regions'] = (0, 0) if new == published else token_changes(published, new)
    row['changed'] = new != published
    if row['changed']:
        target = out / spec['relative']
        target.parent.mkdir(parents=True, exist_ok=True)
        # Same convention as the published masters (text mode, CRLF on Windows).
        target.write_text(generated, encoding='utf8')
        row['overlay'] = str(target.relative_to(out)).replace('\\', '/')
        row['overlay_sha256'] = sha(target.read_bytes())
    row['site_values'] = [dict(code=s['code'], offset=s['offset'], build=s['build'], folded=s['folded'],
                               elems=[[e[0], e[1], repr(e[2])] if e[0] == 'C' else list(e) for e in s['elems']],
                               before=b, after=a)
                          for s, b, a in zip(sites, before, after)]
    row['seconds'] = round(time.time() - started, 2)
    return dict(row, status='verified')


def result_path(out, spec):
    return out / 'results' / spec['corpus'] / (spec['id'] + '.json')


def worker(args):
    out = Path(args.out).resolve()
    for spec in json.loads(Path(args.specs).read_text(encoding='utf8')):
        (out / 'current.txt').write_text(json.dumps(spec), encoding='utf8')
        try:
            row = verify(spec, out)
        except Exception as error:
            row = dict(spec, status='error', error=repr(error)[:400], decoder_fingerprint=fingerprint())
        path = result_path(out, spec)
        path.parent.mkdir(parents=True, exist_ok=True)
        write_json(path, row)
        print(spec['corpus'], spec['id'], row['status'], row.get('after'), flush=True)


def selected(spec):
    """Sources containing a list/set fed by plain loads; no other source can change."""
    data = Path(spec['pyc']).read_bytes()
    return bool(spec['py']) and bool(bytecode_sites(data[8:]))


def done(out, spec, decoder):
    try:
        row = json.loads(result_path(out, spec).read_text(encoding='utf8'))
        return row['decoder_fingerprint'] == decoder and row['pyc_sha256'] == spec['pyc_sha256']
    except (OSError, ValueError, KeyError):
        return False


def run(args):
    out = Path(args.out).resolve()
    if PUBLISHED.resolve() in out.parents or out == PUBLISHED.resolve():
        raise ValueError('overlay must be outside recovered-client')
    if subprocess.run(['git', 'check-ignore', '-q', str(out / 'probe')], cwd=ROOT).returncode:
        raise ValueError('overlay directory is not ignored by git')
    out.mkdir(parents=True, exist_ok=True)
    specs = [s for s in inventory() if s['corpus'] in args.corpus]
    write_json(out / 'inventory.json', specs)
    chosen = [s for s in specs if selected(s)]
    decoder = fingerprint()
    pending = [s for s in chosen if not done(out, s, decoder)]
    print('inventory', len(specs), 'selected', len(chosen), 'pending', len(pending), flush=True)
    while pending:
        chunk, pending = pending[:args.chunk], pending[args.chunk:]
        specs_file = out / 'chunk.json'
        write_json(specs_file, chunk)
        command = [sys.executable, '-X', 'utf8', __file__, 'worker', '--out', str(out), '--specs', str(specs_file)]
        try:
            subprocess.run(command, timeout=args.timeout, check=False)
        except subprocess.TimeoutExpired:
            stuck = json.loads((out / 'current.txt').read_text(encoding='utf8'))
            write_json(result_path(out, stuck), dict(stuck, status='timeout', decoder_fingerprint=decoder,
                                                     seconds=args.timeout))
        pending = [s for s in chunk if not result_path(out, s).exists()] + pending


_LITERALS = {}


def shared_literals(cache):
    if cache not in _LITERALS:
        _LITERALS[cache] = Literals(cache)
    return _LITERALS[cache]


def recheck(row, out):
    """Reclassify every site with the current comparator from hash-checked stored texts."""
    data = Path(row['pyc']).read_bytes()
    published = Path(row['py']).read_bytes()
    if sha(data) != row['pyc_sha256'] or sha(published) != row['py_sha256']:
        raise ValueError('input changed since verification: %s %s' % (row['corpus'], row['id']))
    published = comparable(published.decode('utf8'))
    new = published
    if row['changed']:
        overlay = (out / row['overlay']).read_bytes()
        if sha(overlay) != row['overlay_sha256']:
            raise ValueError('overlay changed since verification: ' + row['overlay'])
        new = comparable(overlay.decode('utf8'))
    sites = bytecode_sites(data[8:])
    literals = shared_literals(out / '.grammar-cache')
    before = classify(sites, literals.collect(published))
    after = classify(sites, literals.collect(new))
    row['before'], row['after'] = Counter(before), Counter(after)
    # The old renderer reproduces the published text, and it prints co_consts indices for every
    # folded constant, so a folded site is defective there whenever indices differ from values.
    row['defective_by_construction'] = sum(s['folded'] and site_key(s) != site_key(s, indices=True) for s in sites)
    row['regions'], row['unexpected_regions'] = token_changes(published, new) if new != published else (0, 0)
    for value, b, a in zip(row['site_values'], before, after):
        value['before'], value['after'] = b, a


def summarize(args):
    out = Path(args.out).resolve()
    specs = json.loads((out / 'inventory.json').read_text(encoding='utf8'))
    totals, files = {}, []
    # Streamed one file at a time: per-site values go straight to JSON Lines.
    values = (out / 'site_values.jsonl.tmp').open('w', encoding='utf8')
    for spec in specs:
        path = result_path(out, spec)
        row = json.loads(path.read_text(encoding='utf8')) if path.exists() else None
        total = totals.setdefault(spec['corpus'], Counter())
        total['inventory'] += 1
        if row is None:
            continue
        total['processed'] += 1
        total['status_' + row['status']] += 1
        if row['status'] != 'verified':
            files.append(dict(corpus=spec['corpus'], id=spec['id'], status=row['status']))
            continue
        recheck(row, out)
        for key in ('sites', 'folded_sites', 'defective_by_construction', 'regions', 'unexpected_regions'):
            total[key] += row[key]
        for key in ('before', 'after'):
            for name, count in row[key].items():
                total['%s_%s' % (key, name)] += count
        total['old_reproduces_published'] += row['old_reproduces_published']
        total['changed'] += row['changed']
        values.write(json.dumps({'%s:%s' % (spec['corpus'], spec['id']): row['site_values']}) + '\n')
        if row['changed'] or row['after'].get('match', 0) != row['sites'] or not row['old_reproduces_published']:
            files.append({k: row.get(k) for k in (
                'corpus', 'id', 'virtual', 'pyc_sha256', 'py_sha256', 'overlay', 'overlay_sha256', 'sites',
                'folded_sites', 'defective_by_construction', 'before', 'after', 'regions', 'unexpected_regions', 'old_reproduces_published')})
    values.close()
    (out / 'site_values.jsonl.tmp').replace(out / 'site_values.jsonl')
    record = dict(version=VERSION, decoder_fingerprint=fingerprint(), overlay_root=str(out.relative_to(ROOT)).replace('\\', '/'),
                  totals={k: dict(sorted(v.items())) for k, v in totals.items()}, files=files)
    write_json(out / 'manifest.json', record)
    if args.manifest:
        for row in record['files']:
            if row.get('virtual'):
                row['virtual'] = row['virtual'].replace('\\', '/').split('/script/')[-1]
        Path(args.manifest).parent.mkdir(parents=True, exist_ok=True)
        write_json(Path(args.manifest), record)
    print(json.dumps(record['totals'], indent=1))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest='command', required=True)
    for name in ('run', 'worker', 'summarize'):
        command = sub.add_parser(name)
        command.add_argument('--out', required=True)
        if name == 'run':
            command.add_argument('--corpus', nargs='+', default=['original', 'revival', 'active'])
            command.add_argument('--chunk', type=int, default=40)
            command.add_argument('--timeout', type=int, default=1800)
        if name == 'worker':
            command.add_argument('--specs', required=True)
        if name == 'summarize':
            command.add_argument('--manifest')
    args = parser.parse_args()
    {'run': run, 'worker': worker, 'summarize': summarize}[args.command](args)


if __name__ == '__main__':
    main()
