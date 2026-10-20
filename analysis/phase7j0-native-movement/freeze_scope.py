"""Write the PROPOSED 7J-0 scope freeze (a DeepSeek baseline, not owner authorization)."""
import hashlib
import json
from pathlib import Path

PHASE = Path(__file__).resolve().parent
FROZEN = ('RESEARCH.md', 'SCOPING.md', 'DEEPSEEK_HANDOFF.md', 'entry.json', 'source_hashes.json',
          'native_movement.json', 'native_bindings.py', 'ExportMovement.java', 'record_entry.py')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


if __name__ == '__main__':
    target = PHASE / 'scope_freeze.json'
    if target.exists():
        raise SystemExit('scope_freeze.json already exists')
    entry = json.loads((PHASE / 'entry.json').read_text(encoding='utf-8'))
    record = dict(phase='7J-0', status='PROPOSED; not owner-approved; owner decisions D1-D4 pending',
                  baseline_head=entry['head'], files={name: sha(PHASE / name) for name in FROZEN},
                  appendable=['unresolved.md'],
                  note='Implementers verify these hashes and never edit the frozen files.')
    target.write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(record['files'], indent=2))
