"""Build project-authored parent-tile probe after fresh device/image hash gates."""
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
EXPECTED = '63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


if __name__ == '__main__':
    session = sys.argv[1]
    assert re.fullmatch('session[0-9]+', session)
    private = HERE / 'private' / session
    assert json.loads((private / 'package-hashes-before.json').read_text())[1] == EXPECTED
    assert sha(ROOT / 'extracted-apk/lib/arm64-v8a/libclient.so') == EXPECTED
    from parent_tile_prediction_sol2 import derive, TARGET
    frozen = json.loads(TARGET.read_text())
    assert frozen == derive()
    probe = HERE / 'parent_tile_probe_sol2.py'
    text = probe.read_bytes().replace(b'__SPECS__', repr(frozen['specs']).encode())
    assert b'__SPECS__' not in text
    sys.path.insert(0, str(ROOT / 'dev-overrides'))
    spec = importlib.util.spec_from_file_location('parent_tile_prepare', ROOT / 'dev-overrides/prepare.py')
    prepare = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(prepare)
    original = prepare.build
    prepare.build = lambda source, name: original(source + b'\n' + text, name)
    sys.argv = ['prepare.py', 'combat-observe']
    prepare.main()
    generated = ROOT / 'dev-overrides/generated/script/game_hall/__init__.nxs'
    (private / 'observer.nxs').write_bytes(generated.read_bytes())
    with (HERE / ('build-parent-tile-sol2-' + session + '.json')).open('x') as stream:
        json.dump(dict(native_sha256=EXPECTED, probe_sha256=sha(probe), predictions_sha256=sha(TARGET),
                       overlay_sha256=sha(generated), session=session), stream, indent=2)
    print('Hash-gated parent-tile probe overlay built')
