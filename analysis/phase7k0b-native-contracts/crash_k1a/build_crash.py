"""Build the diagnostic observer only from frozen inputs and the installed ARM64 gate."""
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import crash_oracle as oracle


if __name__ == '__main__':
    oracle.gate()
    frozen = json.loads(oracle.FROZEN.read_text())
    assert frozen == oracle.forecast()
    private = HERE / 'private/session0'
    assert json.loads((private / 'package-hashes-before.json').read_text())[1] == oracle.v9.NATIVE
    path = HERE / 'crash_probe.py'
    source = path.read_bytes().replace(b'__BUILDINGS__', repr(oracle.v9.buildings()).encode())
    source = source.replace(b'__FORCE_SPECS__', repr([r['input'] for r in frozen['cases']]).encode())
    source = source.replace(b'__FROZEN_SHA__', oracle.sha(oracle.FROZEN).encode())
    source = source.replace(b'__PROBE_SHA__', oracle.sha(path).encode())
    assert b'__BUILDINGS__' not in source and b'__FORCE_SPECS__' not in source
    sys.path.insert(0, str(oracle.ROOT / 'dev-overrides'))
    spec = importlib.util.spec_from_file_location('crash_prepare', oracle.ROOT / 'dev-overrides/prepare.py')
    prepare = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(prepare)
    original = prepare.build
    prepare.build = lambda text, name: original(text + b'\n' + source, name)
    sys.argv = ['prepare.py', 'combat-observe']
    prepare.main()
    generated = oracle.ROOT / 'dev-overrides/generated/script/game_hall/__init__.nxs'
    (private / 'observer.nxs').write_bytes(generated.read_bytes())
    with (HERE / 'build-crash-v1.json').open('x', encoding='utf-8') as stream:
        json.dump(dict(native_sha256=oracle.v9.NATIVE, frozen_sha256=oracle.sha(oracle.FROZEN),
                       source_probe_sha256=oracle.sha(path), overlay_sha256=oracle.sha(generated),
                       compiled_source_sha256=__import__('hashlib').sha256(source).hexdigest()), stream, indent=2)
        stream.write('\n')
    print('Hash-gated prospective crash diagnostic observer built')
