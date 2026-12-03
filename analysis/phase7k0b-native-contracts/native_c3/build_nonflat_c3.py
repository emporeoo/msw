"""Build the unchanged authored v14 probe with held-out frozen inputs."""
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
import force_nonflat_c3 as candidate


if __name__ == '__main__':
    frozen = json.loads(candidate.FROZEN.read_text())
    assert frozen == candidate.forecast()
    private = HERE / 'private/session0'
    assert json.loads((private / 'package-hashes-before.json').read_text())[1] == candidate.v9.NATIVE
    assert candidate.sha(ROOT / 'extracted-apk/lib/arm64-v8a/libclient.so') == candidate.v9.NATIVE
    path = candidate.NATIVE_DIR / 'force_probe_v14.py'
    source = path.read_bytes()
    source = source.replace(b'__BUILDINGS__', repr(candidate.v9.buildings()).encode())
    source = source.replace(b'__FORCE_SPECS__', repr([r['input'] for r in frozen['cases']]).encode())
    source = source.replace(b'phase7k0-b-force-v14.json', b'phase7k0-b-force-nonflat-c3.json')
    source = source.replace(b'PHASE7K0B_FORCE_V14_DONE', b'PHASE7K1A_FORCE_NONFLAT_C3_DONE')
    assert b'__BUILDINGS__' not in source and b'__FORCE_SPECS__' not in source
    sys.path.insert(0, str(ROOT / 'dev-overrides'))
    spec = importlib.util.spec_from_file_location('c3_prepare', ROOT / 'dev-overrides/prepare.py')
    prepare = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(prepare)
    original = prepare.build
    prepare.build = lambda text, name: original(text + b'\n' + source, name)
    sys.argv = ['prepare.py', 'combat-observe']
    prepare.main()
    generated = ROOT / 'dev-overrides/generated/script/game_hall/__init__.nxs'
    (private / 'observer.nxs').write_bytes(generated.read_bytes())
    with (HERE / 'build-nonflat-c3.json').open('x', encoding='utf-8') as stream:
        json.dump(dict(native_sha256=candidate.v9.NATIVE, source_probe_sha256=candidate.sha(path),
                       predictions_sha256=candidate.sha(candidate.FROZEN), overlay_sha256=candidate.sha(generated),
                       compiled_source_sha256=__import__('hashlib').sha256(source).hexdigest()), stream, indent=2)
        stream.write('\n')
    print('Hash-gated held-out nonflat observer built')
