"""Seal and verify publishable files after the secret audit."""
import hashlib
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
audit = json.loads((OUT / 'secret_audit.json').read_text())
assert audit['raw_secret_matches'] == [] and audit['private_evidence_ignored']
paths = {p for p in OUT.rglob('*') if p.is_file() and p.name != 'final_manifest.json'
         and not {'private', '__pycache__'} & set(p.relative_to(OUT).parts)}
paths.update(ROOT / name for name in json.loads((OUT / 'implementation_hashes.json').read_text()))
paths.update(ROOT / name for name in ('HANDOFF.md', 'ROADMAP.md', 'README.md', 'ARCHITECTURE.md',
             'server/combat_gateway/README.md', 'server/dev_gateway/README.md'))
rows = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(paths)}
(OUT / 'final_manifest.json').write_text(json.dumps(rows, indent=2) + '\n')
for name, expected in rows.items():
    assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == expected, name
print('Final manifest verified:', len(rows), 'publishable files')
