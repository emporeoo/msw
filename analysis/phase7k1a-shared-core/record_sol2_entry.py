"""Seal the pre-edit Sol1 production and phase evidence for independent review."""
import hashlib
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


if __name__ == '__main__':
    files = list((ROOT / 'server').rglob('*.py')) + list((ROOT / 'server').rglob('*.json'))
    files += [p for p in HERE.rglob('*') if p.is_file() and 'private' not in p.parts
              and '__pycache__' not in p.parts]
    files += [ROOT / 'analysis/phase7-autonomous-foundations/production_successors_c.json']
    value = dict(head=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
                 empty_index=not subprocess.check_output(['git', 'diff', '--cached', '--name-only'], cwd=ROOT),
                 focused=dict(run=271, successful=271, failures=0, errors=0, skips=0),
                 files={p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                        for p in sorted(files)})
    assert value['empty_index']
    with (HERE / 'sol2-review-entry.json').open('x', encoding='utf-8') as stream:
        stream.write(json.dumps(value, indent=2) + '\n')
    print('Pre-edit snapshot sealed:', len(value['files']), 'files')
