"""Build the established combat-observe overlay with the 7D-2 native probe appended.

Writes only dev-overrides/generated (ignored, removed by device_probe.py cleanup) and
a private copy under private/client0/. The probe runs at game_hall import, before any
login; the staged server_list points to the unused LAN development port.
"""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
sys.path.insert(0, str(ROOT / 'dev-overrides'))
spec = importlib.util.spec_from_file_location('prepare', ROOT / 'dev-overrides/prepare.py')
prepare = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prepare)
build = prepare.build
probe = (OUT / 'private/lifecycle_probe.py').read_bytes()
assert b'def _phase7d2_lifecycle' in probe


def scoped_build(source, filename):
    return build(source + b'\n' + probe, filename)


if __name__ == '__main__':
    prepare.build = scoped_build
    sys.argv = ['prepare.py', 'combat-observe']
    prepare.main()
    target = OUT / 'private/client0'
    target.mkdir(parents=True, exist_ok=True)
    nxs = (ROOT / 'dev-overrides/generated/script/game_hall/__init__.nxs').read_bytes()
    (target / 'observer.nxs').write_bytes(nxs)
    (target / 'observer.json').write_text(json.dumps(dict(
        probe_sha256=hashlib.sha256(probe).hexdigest(),
        observer_sha256=hashlib.sha256(nxs).hexdigest()), indent=2) + '\n')
    print('Prepared 7D-2 probe observer', hashlib.sha256(nxs).hexdigest())
