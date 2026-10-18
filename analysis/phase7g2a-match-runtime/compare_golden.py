"""Compare pre-change and post-change golden traces for Phase 7G-2A.

Gate A1:
* single-session scenarios must be byte-for-byte identical in sequence;
* paired scenarios must keep the same per-session frame multiset and the same
  order within each frame, with any inter-session interleaving difference listed.

Run:
  .venv\\Scripts\\python.exe analysis/phase7g2a-match-runtime/compare_golden.py
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
PHASE = ROOT / 'analysis/phase7g2a-match-runtime'
PRE = PHASE / 'checkpoints/prechange/traces.json'
POST = PHASE / 'checkpoints/postchange/traces.json'
OUT = PHASE / 'golden_comparison.json'

PAIRED = ('paired_movement_order_forward', 'paired_movement_order_reverse',
          'paired_concurrent_drivers', 'paired_lost_hall_shutdown')


def frames(session):
    return [(name, value) for name, value in session['frames']]


def first_difference(a, b):
    for index, (left, right) in enumerate(zip(a, b)):
        if left != right:
            return index, left, right
    if len(a) != len(b):
        return min(len(a), len(b)), None, None
    return None


def main():
    pre = json.loads(PRE.read_text())
    post = json.loads(POST.read_text())
    if set(pre['scenarios']) != set(post['scenarios']):
        raise SystemExit('scenario sets differ')
    results = {}
    ok = True
    for name in sorted(pre['scenarios']):
        before = pre['scenarios'][name]['sessions']
        after = post['scenarios'][name]['sessions']
        entry = dict(sessions=len(before), frames=[len(s['frames']) for s in before],
                     mode='paired' if name in PAIRED else 'single')
        differences = []
        for index, (left, right) in enumerate(zip(before, after)):
            a, b = frames(left), frames(right)
            if a == b:
                entry[f'session_{index}'] = 'identical'
                continue
            if name in PAIRED:
                same_multiset = Counter(a) == Counter(b)
                within_frame = [n for n, _ in a] == [n for n, _ in b]
                detail = dict(multiset_identical=same_multiset,
                              name_sequence_identical=within_frame,
                              first_difference=first_difference(a, b)[0],
                              before_length=len(a), after_length=len(b))
                entry[f'session_{index}'] = detail
                if not (same_multiset and within_frame):
                    ok = False
                    differences.append(detail)
            else:
                index_at, left_frame, right_frame = first_difference(a, b)
                detail = dict(first_difference=index_at,
                              before=None if left_frame is None else left_frame,
                              after=None if right_frame is None else right_frame,
                              before_length=len(a), after_length=len(b))
                entry[f'session_{index}'] = detail
                ok = False
                differences.append(detail)
        entry['differences'] = differences
        results[name] = entry
    document = dict(
        phase='7G-2A',
        gate='A1 golden replay',
        prechange=dict(sha256=hashlib.sha256(PRE.read_bytes()).hexdigest(),
                       bytes=PRE.stat().st_size),
        postchange=dict(sha256=hashlib.sha256(POST.read_bytes()).hexdigest(),
                        bytes=POST.stat().st_size),
        paired_rule='per-session multiset identical and frame-name order identical; '
                    'inter-session interleaving may differ only where the old code '
                    'depended on poll order',
        single_rule='byte-for-byte identical outbound frames in sequence',
        passed=ok,
        scenarios=results,
    )
    OUT.write_text(json.dumps(document, indent=1, sort_keys=True) + '\n')
    print(json.dumps(dict(passed=ok, scenarios=len(results),
                          differing=[n for n, e in results.items() if e['differences']]),
                     indent=1))
    raise SystemExit(0 if ok else 1)


if __name__ == '__main__':
    main()
