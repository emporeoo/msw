"""Freeze only before any production or historical-test byte has changed."""
from datetime import datetime, timezone
import json
from baseline import ROOT, PHASE, sha

baseline = json.loads((PHASE / 'baseline.json').read_text())
for name, expected in (baseline['production'] | baseline['protected']).items():
    if sha(ROOT / name) != expected:
        raise ValueError('pre-freeze byte changed: ' + name)
record = dict(phase='7H-2', timestamp_utc=datetime.now(timezone.utc).isoformat(),
    head=baseline['head'], production_changed=False, accepted_tests_changed=False,
    files={name: sha(PHASE / name) for name in (
        'SCOPING.md', 'baseline.json', 'TEST_SUPERSESSION_PROPOSAL.md')},
    owner_contract_decision='pending', all_required_deliverables_retained=True)
with (PHASE / 'scope_freeze.json').open('x', encoding='utf-8') as stream:
    json.dump(record, stream, indent=2)
    stream.write('\n')
print(json.dumps(record, indent=2))
