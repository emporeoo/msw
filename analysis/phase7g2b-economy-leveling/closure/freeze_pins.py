"""Write closure/current_hashes_v4.json; v3 and earlier pin files stay unchanged."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PHASE = ROOT / 'analysis/phase7g2b-economy-leveling'
V3 = PHASE / 'continuation/current_hashes_v3.json'
V3_SHA256 = '9e42f82ad555334edf1209e164d0fa4fe2165122fe639cfb18ca0280de5c3731'
PROPOSAL = 'analysis/phase7g2b-economy-leveling/supersession_proposal.md'
ADDED = (
    'analysis/phase7g2b-economy-leveling/run_tests_rescoped.py',
    'analysis/phase7g2b-economy-leveling/closure/redact_proposal.py',
    'analysis/phase7g2b-economy-leveling/closure/redaction_record.json',
    'analysis/phase7g2b-economy-leveling/continuation/opus_l0_schema_recheck.py',
    'analysis/phase7g2b-economy-leveling/continuation/opus_l0_schema_recheck.json',
    'server/combat_gateway/tests/test_phase7g2b_closure.py',
)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


if __name__ == '__main__':
    if sha(V3) != V3_SHA256:
        raise ValueError('v3 pin file changed')
    redaction = json.loads((PHASE / 'closure/redaction_record.json').read_text())
    previous = json.loads(V3.read_text())
    pins = {}
    for name, expected in previous.items():
        actual = sha(ROOT / name)
        if name == PROPOSAL:
            if (expected, actual) != (redaction['original_sha256'], redaction['redacted_sha256']):
                raise ValueError('proposal is not the recorded redaction of its v3 pin')
        elif actual != expected:
            raise ValueError('unapproved change since v3: ' + name)
        pins[name] = actual
    for name in ADDED:
        if name in pins:
            raise ValueError('duplicate pin: ' + name)
        pins[name] = sha(ROOT / name)
    destination = PHASE / 'closure/current_hashes_v4.json'
    with destination.open('x') as stream:
        stream.write(json.dumps(dict(sorted(pins.items())), indent=2) + '\n')
    print(len(previous), 'v3 pins carried;', len(ADDED), 'added; sha256', sha(destination))
