"""Choose a fixed, bounded sample using metadata and already recovered import paths."""

import argparse
from collections import Counter
import json
from pathlib import Path
import re
import struct


def murmur3(data, seed=0x9747B28C):
    mask = 0xffffffff
    def rot(v, n): return ((v << n) | (v >> (32 - n))) & mask
    h = seed
    end = len(data) // 4 * 4
    for offset in range(0, end, 4):
        k = struct.unpack_from('<I', data, offset)[0]
        k = rot(k * 0xcc9e2d51 & mask, 15) * 0x1b873593 & mask
        h = rot(h ^ k, 13)
        h = (h * 5 + 0xe6546b64) & mask
    tail = int.from_bytes(data[end:], 'little')
    if tail: h ^= rot(tail * 0xcc9e2d51 & mask, 15) * 0x1b873593 & mask
    h ^= len(data)
    h ^= h >> 16
    h = h * 0x85ebca6b & mask
    h ^= h >> 13
    h = h * 0xc2b2ae35 & mask
    return (h ^ (h >> 16)) & mask


def choose(directory, previous_report, count):
    old = json.loads(previous_report.read_text())
    excluded = {Path(row['input']).name for row in old} | {'f416002a.bin'}
    candidates = {p.name: p for p in directory.glob('*.bin') if p.name not in excluded}
    sizes = {name: path.stat().st_size for name, path in candidates.items()}
    known = set()
    hints = set()
    for row in old:
        module = row['filename'].split('full/')[-1].replace('\\', '/')
        if module.startswith('script/'): module = module[7:]
        known.add(module)
        text = Path(row['source']).read_text(encoding='utf8')
        for match in re.finditer(r'^\s*(?:from\s+([\w.]+)\s+import|import\s+([^\n]+))', text, re.M):
            names = [match[1]] if match[1] else [part.strip().split()[0] for part in match[2].split(',')]
            for name in names:
                base = name.replace('.', '/')
                hints.update((base + '.py', base + '/__init__.py'))
                hints.add(str(Path(module).parent / (base + '.py')).replace('\\', '/'))
    for name in ('contextlib', 'traceback', 'functools', 'threading', 'weakref', 'collections',
                 'inspect', 'pickle', 'urllib', 'urllib2', 'httplib', 'logging', 'json', 're',
                 'socket', 'os', 'types', 'itertools', 'heapq', 'Queue', 'pkgutil', 'abc', 'copy',
                 'both/yield_mgr', 'both/class_utils', 'gcore/systems/system', 'ui/panel_mgr',
                 'launcher/launcher', 'launcher/__init__', 'both/__init__', 'gcore/__init__',
                 'gvisual/__init__', 'game_ui/__init__', 'engine/__init__', 'game/__init__'):
        hints.update((name + '.py', name + '/__init__.py'))
    def variants(module):
        nxs = module[:-3] + '.nxs'
        pieces = nxs.split('/')
        for index in range(len(pieces)):
            suffix = '/'.join(pieces[index:])
            yield suffix
            yield suffix.replace('/', '\\')
        yield 'script/' + nxs
        yield ('script/' + nxs).replace('/', '\\')
    verified = sum(any('%08x.bin' % murmur3(s.encode()) == Path(row['input']).name
                       for s in variants(row['filename'].split('full/')[-1].replace('\\', '/').removeprefix('script/')))
                   for row in old)
    selected = {}
    def add(name, reason, hint=None):
        if len(selected) < count and name in candidates:
            selected.setdefault(name, {'input': str(candidates[name].resolve()), 'size': sizes[name],
                                       'reason': reason, 'hint': hint})
    for hint in sorted(hints):
        for variant in variants(hint):
            name = '%08x.bin' % murmur3(variant.encode())
            add(name, 'import_or_control_flow_target', hint)
            if len(selected) >= min(140, count // 2): break
        if len(selected) >= min(140, count // 2): break
    ordered = sorted(candidates, key=lambda n: (sizes[n], n))
    def quantiles(pool, number, reason):
        if not pool: return
        for index in range(number):
            position = round(index * (len(pool) - 1) / max(1, number - 1))
            while pool[position] in selected:
                position = (position + 1) % len(pool)
                if all(n in selected for n in pool): return
            add(pool[position], reason)
    quantiles([n for n in ordered if sizes[n] <= 600], 40, 'very_small_quantile')
    quantiles([n for n in ordered if sizes[n] >= 10000], 45, 'large_quantile')
    for name in ordered[-10:]: add(name, 'largest_extremes')
    quantiles([n for n in ordered if 600 < sizes[n] < 10000], count - len(selected), 'medium_quantile')
    if len(selected) < count: quantiles(ordered, count - len(selected), 'remaining_quantile')
    if len(selected) != count: raise ValueError('sample count unavailable')
    for row in selected.values():
        with Path(row['input']).open('rb') as stream:
            if stream.read(2) != bytes.fromhex('aa5b'): raise ValueError('non AA 5B selection')
    return {'strategy': 'import targets plus size strata; original 35 excluded; only selected headers read',
            'hash_matches_in_previous35': verified, 'total_candidates_metadata_only': len(candidates),
            'reasons': dict(Counter(row['reason'] for row in selected.values())),
            'samples': list(selected.values())}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('--previous-report', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--count', type=int, default=300)
    args = parser.parse_args()
    if not 1 <= args.count <= 300: parser.error('bounded selection requires 1..300')
    args.out.mkdir(parents=True, exist_ok=True)
    result = choose(args.directory, args.previous_report, args.count)
    (args.out / 'selection.json').write_text(json.dumps(result, indent=2), encoding='utf8')
    (args.out / 'manifest300.json').write_text(json.dumps([r['input'] for r in result['samples']], indent=2), encoding='utf8')
    print(json.dumps({k: v for k, v in result.items() if k != 'samples'}, indent=2))
