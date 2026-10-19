"""Phase 7I-1 review device session: the delivered ``device_session.py`` with the review observer.

Every mode is the delivered implementation (backup refusal, drift-checked stage, launch,
byte-identical cleanup with its integrity record). Only ``observer`` differs: it builds the
same ``combat-observe`` overlay with ``client_observer_review.py`` (which additionally samples
tower 24's client-side HP) and records ``observer_hashes_review.json``.
"""
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import secrets
import sys

LIVE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('phase7i1_device_session', LIVE / 'device_session.py')
session = importlib.util.module_from_spec(spec)
spec.loader.exec_module(session)
RECEIVER = LIVE / 'client_observer_review.py'


def observer():
    root, private = session.ROOT, session.PRIVATE
    packages = json.loads((private / 'package-hashes-before.json').read_text())
    assert packages[1] == session.NATIVE_SHA256
    sys.path.insert(0, str(root / 'dev-overrides'))
    prepare_spec = importlib.util.spec_from_file_location('prepare', root / 'dev-overrides/prepare.py')
    prepare = importlib.util.module_from_spec(prepare_spec)
    prepare_spec.loader.exec_module(prepare)
    (private / 'epoch.txt').write_text(secrets.token_hex(16))
    receiver = RECEIVER.read_bytes().replace(b'__EPOCH__', (private / 'epoch.txt').read_bytes())
    original_build = prepare.build

    def build(source, filename):
        needle = b'_combat_observe(__builtin__.genv.gate_client)'
        assert source.count(needle) == 1
        return original_build(source.replace(needle, needle + b'\n            _phase7i1_observe()')
                              + b'\n' + receiver, filename)

    prepare.build = build
    sys.argv = ['prepare.py', 'combat-observe']
    prepare.main()
    nxs = (root / 'dev-overrides/generated/script/game_hall/__init__.nxs').read_bytes()
    (private / 'observer.nxs').write_bytes(nxs)
    built = json.loads((root / 'dev-overrides/generated/build.json').read_text())
    session.save(LIVE / 'observer_hashes_review.json', dict(mode=built['mode'],
        observer_sha256=hashlib.sha256(nxs).hexdigest(),
        original_config_sha256=built['original_config_sha256'], native_sha256=session.NATIVE_SHA256,
        receiver_observer_sha256=hashlib.sha256(RECEIVER.read_bytes()).hexdigest()))
    print('review observer built:', built['mode'], hashlib.sha256(nxs).hexdigest()[:16])


if __name__ == '__main__':
    session.PRIVATE.mkdir(parents=True, exist_ok=True)
    modes = dict(observer=observer, stage=session.stage, launch=session.launch,
                 cleanup=session.cleanup)
    if len(sys.argv) not in (2, 3) or sys.argv[1] not in modes:
        raise SystemExit('usage: review_session.py ' + '|'.join(modes) + ' [label]')
    if sys.argv[1] == 'cleanup':
        assert len(sys.argv) == 3 and re.fullmatch('[a-z0-9-]+', sys.argv[2]), 'cleanup needs a label'
        session.cleanup(sys.argv[2])
    else:
        modes[sys.argv[1]]()
