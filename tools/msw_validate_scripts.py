"""Run a bounded validation manifest with the same isolated workers used by batch mode."""

import argparse
from collections import Counter
import json
from pathlib import Path
import sys

from msw_batch import run_jobs, write_json


def validate(manifest, output, keep=False, timeout=120):
    paths = [Path(value) for value in json.loads(manifest.read_text(encoding='utf8'))]
    if not 1 <= len(paths) <= 300: raise ValueError('validation manifest must contain 1..300 inputs')
    rows = run_jobs(paths, output, keep=keep, isolated=True, timeout=timeout)
    stages = sorted({stage for row in rows for stage in row['stages']})
    summary = {'inputs': len(rows), 'fully_recovered': sum(row['fully_recovered'] for row in rows),
               'stages': {stage: dict(Counter(row['stages'].get(stage, 'not_run') for row in rows))
                          for stage in stages}}
    write_json(output / 'summary.json', summary)
    return rows


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--keep-intermediates', action='store_true')
    parser.add_argument('--timeout', type=float, default=120)
    args = parser.parse_args()
    rows = validate(args.manifest, args.out, args.keep_intermediates, args.timeout)
    sys.exit(0 if all(row['fully_recovered'] for row in rows) else 1)
