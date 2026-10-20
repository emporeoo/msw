"""Create a fresh implementation manifest for the authorized 7J-0 completion."""
import hashlib
import json
from pathlib import Path
import sys

PHASE = Path(__file__).resolve().parent
ROOT = PHASE.parents[1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


if __name__ == '__main__':
    version = int(sys.argv[1])
    target = PHASE / ('implementation_pins_v%d.json' % version)
    assert not target.exists()
    complete = len(sys.argv) == 3 and sys.argv[2] == 'complete'
    if complete:
        assert json.loads((PHASE / 'completion-preservation-final-1.json').read_text())['status'] == 'READY FOR OPUS REVIEW'
        assert json.loads((PHASE / 'live-acceptance-completion-1.json').read_text())['verdict'] == 'PASS'
        tests = json.loads((PHASE / 'tests-completion-final-2.json').read_text())
        assert tests['passed'] and tests['tests_run'] == 826 and tests['successful_tests'] == 825
        assert json.loads((PHASE / 'environment-service-completion-1.json').read_text())['database_stopped']
    prior = json.loads((PHASE / 'implementation_pins_v4.json').read_text())
    for name, digest in prior['pins'].items():
        assert sha(ROOT / name) == digest, name
    files = [p for p in PHASE.rglob('*') if p.is_file() and 'private' not in p.parts
             and '__pycache__' not in p.parts and not p.name.startswith(
                 ('implementation_pins_', 'tests-', 'publication-audit-', 'environment-'))]
    files.append(ROOT / 'server/combat_gateway/ai_movement.py')
    if complete:
        files.extend(ROOT / name for name in ('HANDOFF.md', 'ROADMAP.md'))
    superseded = {}
    for name, old in prior['superseded'].items():
        superseded[name] = dict(original_sha256=old['original_sha256'], resulting_sha256=sha(ROOT / name),
            changed=old['original_sha256'] != sha(ROOT / name),
            authorization='OWNER_DECISIONS_ADDENDUM_v1.md', exercised='Stage B, owner addendum v2')
    state = 'Stage B and Stage C passed; READY FOR OPUS REVIEW' if complete else 'Authorized end-to-end completion in progress'
    record = dict(phase='7J-0', version=version, stage_completed=state,
        authorization='OWNER_DECISIONS_ADDENDUM_v2.md', superseded=superseded,
        pins={p.relative_to(ROOT).as_posix(): sha(p) for p in sorted(files)})
    target.write_text(json.dumps(record, indent=2) + '\n')
    print('sealed', version, len(files))
