"""Build only project-authored probes; gate the installed and host ARM64 images."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NATIVE = '63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('probe', choices=['domain_v9'])
    parser.add_argument('session')
    args = parser.parse_args()
    assert re.fullmatch('session[0-9]+', args.session)
    private = HERE / 'private' / args.session
    assert json.loads((private / 'package-hashes-before.json').read_text())[1] == NATIVE
    assert sha(ROOT / 'extracted-apk/lib/arm64-v8a/libclient.so') == NATIVE
    source = (HERE / 'selection_probe_v9.py').read_bytes() + bytes([10]) + (HERE / 'force_probe_v9.py').read_bytes()
    buildings = ROOT / 'analysis/phase7c9-collision-replication/mapper_buildings.json'
    source = source.replace(b'__BUILDINGS__', repr(json.loads(buildings.read_text())).encode())
    sys.path.insert(0, str(HERE))
    import domain_sweep_v9 as frozen
    assert (HERE / 'domain_predictions_v9.json').is_file(), 'freeze predictions first'
    grid = frozen.terrain().grid
    source = source.replace(b'__SPECS__', repr(frozen.selection_specs(grid)).encode())
    source = source.replace(b'__FORCE_SPECS__', repr(frozen.force_specs(grid)).encode())
    assert b'__BUILDINGS__' not in source and b'__SPECS__' not in source and b'__FORCE_SPECS__' not in source
    sys.path.insert(0, str(ROOT / 'dev-overrides'))
    spec = importlib.util.spec_from_file_location('k0b_prepare', ROOT / 'dev-overrides/prepare.py')
    prepare = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(prepare)
    original = prepare.build
    prepare.build = lambda text, name: original(text + b'\n' + source, name)
    sys.argv = ['prepare.py', 'combat-observe']
    prepare.main()
    generated = ROOT / 'dev-overrides/generated/script/game_hall/__init__.nxs'
    (private / 'observer.nxs').write_bytes(generated.read_bytes())
    record = HERE / ('build-' + args.probe + '-' + args.session + '.json')
    with record.open('x', encoding='utf-8') as stream:
        json.dump(dict(native_sha256=NATIVE, probe=args.probe, probe_sha256=sha(HERE / 'selection_probe_v9.py'),
            force_probe_sha256=sha(HERE / 'force_probe_v9.py'),
            predictions_sha256=sha(HERE / 'domain_predictions_v9.json'),
            overlay_sha256=sha(generated), buildings_sha256=sha(buildings), session=args.session), stream, indent=2)
        stream.write('\n')
    print('Hash-gated probe built')
