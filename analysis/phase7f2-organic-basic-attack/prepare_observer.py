"""Build the established reversible login observer plus read-only lifecycle sampling."""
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
observer = (OUT / 'client_observer.py').read_bytes()


def scoped_build(source, filename):
    needle = b'_combat_observe(__builtin__.genv.gate_client)'
    assert source.count(needle) == 1
    return build(source.replace(needle, needle + b'\n            _phase7f2_observe()') + b'\n' + observer, filename)


if __name__ == '__main__':
    packages = json.loads((OUT / 'private/client0/package-hashes-before.json').read_text())
    assert packages[1] == '63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f'
    prepare.build = scoped_build
    sys.argv = ['prepare.py', 'combat-observe']
    prepare.main()
    nxs = (ROOT / 'dev-overrides/generated/script/game_hall/__init__.nxs').read_bytes()
    target = OUT / 'private/client0'
    target.mkdir(parents=True, exist_ok=True)
    (target / 'observer.nxs').write_bytes(nxs)
    (OUT / 'observer_hashes.json').write_text(json.dumps(dict(
        source_sha256=hashlib.sha256(observer).hexdigest(),
        observer_sha256=hashlib.sha256(nxs).hexdigest()), indent=2) + '\n')
