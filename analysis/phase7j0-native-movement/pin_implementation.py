"""Write the 7J-0 implementation pin manifest (versioned; never overwrites a version).

Records the hash of every file this phase added or changed, plus the two owner-authorized
production supersessions from ``OWNER_DECISIONS_ADDENDUM_v1.md`` C1. Because Stage B never
started, no production file was changed: the supersession entries therefore carry the
authorization and the *original* hashes, and ``resulting_sha256`` equals the original. The
runner's resolver (``preflight.supersessions``) accepts that state and will keep accepting
it only while the files still match those hashes.
"""
import hashlib
import json
from pathlib import Path
import sys

PHASE = Path(__file__).resolve().parent
ROOT = PHASE.parents[1]
ADDENDUM = 'OWNER_DECISIONS_ADDENDUM_v1.md'
SUPERSEDABLE = {
    'server/combat_gateway/combat_damage.py': '46e66895fd6d8f4e5836ec984382ba671842d2e96fafc8f416e2491bb1347a79',
    'server/combat_gateway/match_runtime.py': 'a9b7a50f42670601a1d7c9581ef769e2cab8e72fc48dd2eb7ae61bc34acd50c6',
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    version = int(sys.argv[1])
    target = PHASE / ('implementation_pins_v%d.json' % version)
    if target.exists():
        raise ValueError('pin version already exists')
    files = sorted(p for p in PHASE.rglob('*') if p.is_file()
                   and 'private' not in p.parts and '__pycache__' not in p.parts
                   and not p.name.startswith(('implementation_pins_', 'tests-',
                                              'publication-audit-', 'environment-')))
    pins = {p.relative_to(ROOT).as_posix(): sha(p) for p in files}
    superseded = {}
    for name, original in SUPERSEDABLE.items():
        current = sha(ROOT / name)
        superseded[name] = dict(original_sha256=original, resulting_sha256=current,
                                changed=current != original, authorization=ADDENDUM,
                                exercised='no: Stage B did not start (CONTRACT_CONFLICT.md)')
    record = dict(phase='7J-0', version=version, stage_completed='Stage 0 and Stage A only',
                  supersession_authorization=ADDENDUM,
                  supersession_note='The two authorized paths are recorded with their original '
                                    'hashes and were not modified, because Stage B did not start.',
                  pins=pins, superseded=superseded)
    target.write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps(dict(version=version, pins=len(pins),
                          superseded={k: v['changed'] for k, v in superseded.items()})))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
