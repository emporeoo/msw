"""Write the owner-approved 7J-0 final scope freeze; the proposed freeze is preserved unchanged."""
import hashlib
import json
from pathlib import Path

PHASE = Path(__file__).resolve().parent
FROZEN = ('RESEARCH.md', 'SCOPING.md', 'DEEPSEEK_HANDOFF.md', 'DEEPSEEK_HANDOFF_FINAL.md',
          'OWNER_DECISIONS.md', 'owner_approval.json', 'scope_freeze.json', 'entry.json',
          'source_hashes.json', 'native_movement.json', 'native_bindings.py', 'ExportMovement.java',
          'record_entry.py', 'freeze_scope.py', 'freeze_final.py')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


if __name__ == '__main__':
    target = PHASE / 'scope_freeze_final.json'
    if target.exists():
        raise SystemExit('scope_freeze_final.json already exists')
    proposed = json.loads((PHASE / 'scope_freeze.json').read_text(encoding='utf-8'))
    for name, digest in proposed['files'].items():
        if sha(PHASE / name) != digest:
            raise SystemExit('proposed artifact changed after proposal: ' + name)
    approval = json.loads((PHASE / 'owner_approval.json').read_text(encoding='utf-8'))
    if any(d['ruling'] != 'APPROVED' for d in approval['decisions'].values()):
        raise SystemExit('not all owner decisions approved')
    record = dict(phase='7J-0', status='FINAL; owner-approved D1-D4 on ' + approval['date'],
                  baseline_head=proposed['baseline_head'], authoritative_brief='DEEPSEEK_HANDOFF_FINAL.md',
                  supersedes_status_of=['scope_freeze.json', 'SCOPING.md status line'],
                  proposed_versions_preserved=True, master_scope_modified=False,
                  stage_order=['Stage 0 preflight', 'Stage A native oracle (before any production edit)',
                               'Stage B production', 'Stage C one original-client live proof'],
                  files={name: sha(PHASE / name) for name in FROZEN},
                  appendable=['unresolved.md'])
    target.write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(record['files'], indent=2))
