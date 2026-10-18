"""Build the established reversible combat observer for the 7G-2B live run.

No extra client-side observer is added: the match journal on the server is the
authoritative record, and the client runtime log plus screenshots carry the
visible gold/EXP/level milestones.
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

NATIVE = '63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f'


if __name__ == '__main__':
    packages = json.loads((OUT / 'private/client0/package-hashes-before.json').read_text())
    assert packages[1] == NATIVE
    sys.argv = ['prepare.py', 'combat-observe']
    prepare.main()
    nxs = (ROOT / 'dev-overrides/generated/script/game_hall/__init__.nxs').read_bytes()
    target = OUT / 'private/client0'
    target.mkdir(parents=True, exist_ok=True)
    (target / 'observer.nxs').write_bytes(nxs)
    build = json.loads((ROOT / 'dev-overrides/generated/build.json').read_text())
    (OUT / 'observer_hashes.json').write_text(json.dumps(dict(
        mode=build['mode'], observer_sha256=hashlib.sha256(nxs).hexdigest(),
        original_config_sha256=build['original_config_sha256'],
        native_sha256=NATIVE), indent=2) + '\n')
    print('observer built:', build['mode'], hashlib.sha256(nxs).hexdigest()[:16])
