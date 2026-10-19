"""7I-2 correction live session: reuses ``device_session.py`` unchanged, except that the
observer overlay embeds ``client_observer_v2.py`` (adds 661/662 tracking and a read-only
``buff_info_dict`` sample). Hashes go to ``observer_hashes-correction-N.json``; the
original ``observer_hashes.json`` is not touched.

Usage: device_session_v2.py observer <label> | stage | launch | cleanup <label>
"""
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import secrets
import sys

LIVE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('i2_device_session', LIVE / 'device_session.py')
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)


def observer(label):
    target = LIVE / ('observer_hashes-' + label + '.json')
    assert not target.exists(), 'fresh observer label required'
    packages = json.loads((base.PRIVATE / 'package-hashes-before.json').read_text())
    assert packages[1] == base.NATIVE_SHA256
    sys.path.insert(0, str(base.ROOT / 'dev-overrides'))
    prepare_spec = importlib.util.spec_from_file_location('prepare', base.ROOT / 'dev-overrides/prepare.py')
    prepare = importlib.util.module_from_spec(prepare_spec)
    prepare_spec.loader.exec_module(prepare)
    (base.PRIVATE / 'epoch.txt').write_text(secrets.token_hex(16))
    source = LIVE / 'client_observer_v2.py'
    receiver = source.read_bytes().replace(b'__EPOCH__', (base.PRIVATE / 'epoch.txt').read_bytes())
    original_build = prepare.build

    def build(text, filename):
        needle = b'_combat_observe(__builtin__.genv.gate_client)'
        assert text.count(needle) == 1
        return original_build(text.replace(needle, needle + b'\n            _phase7i2_observe()')
                              + b'\n' + receiver, filename)

    prepare.build = build
    sys.argv = ['prepare.py', 'combat-observe']
    prepare.main()
    nxs = (base.ROOT / 'dev-overrides/generated/script/game_hall/__init__.nxs').read_bytes()
    (base.PRIVATE / 'observer.nxs').write_bytes(nxs)
    build_record = json.loads((base.ROOT / 'dev-overrides/generated/build.json').read_text())
    base.save(target, dict(mode=build_record['mode'], observer_sha256=hashlib.sha256(nxs).hexdigest(),
        original_config_sha256=build_record['original_config_sha256'], native_sha256=base.NATIVE_SHA256,
        receiver_observer_sha256=hashlib.sha256(source.read_bytes()).hexdigest()))
    print('observer v2 built:', build_record['mode'], hashlib.sha256(nxs).hexdigest()[:16])


if __name__ == '__main__':
    base.PRIVATE.mkdir(parents=True, exist_ok=True)
    mode = sys.argv[1] if len(sys.argv) > 1 else ''
    if mode in ('observer', 'cleanup'):
        assert len(sys.argv) == 3 and re.fullmatch('[a-z0-9-]+', sys.argv[2]), 'label required'
        (observer if mode == 'observer' else base.cleanup)(sys.argv[2])
    elif mode in ('stage', 'launch') and len(sys.argv) == 2:
        getattr(base, mode)()
    else:
        raise SystemExit(__doc__)
