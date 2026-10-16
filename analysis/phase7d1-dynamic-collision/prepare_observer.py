"""Compile the established observer for each retained endpoint."""
import importlib.util
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
sys.path.insert(0, str(ROOT / 'dev-overrides'))
spec = importlib.util.spec_from_file_location('prepare', ROOT / 'dev-overrides/prepare.py')
prepare = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prepare)
build = prepare.build
index = int(sys.argv[1])
probe = Path(sys.argv[2]).read_bytes() if len(sys.argv) > 2 else b''


def scoped_build(source, filename):
    if index:
        source = source.replace(b'22104', b'22114')
    if b'def _phase7d1_install_control' in probe:
        source = source.replace(b'_combat_observe(__builtin__.genv.gate_client)',
            b'_combat_observe(__builtin__.genv.gate_client)\n            _phase7d1_install_control()')
    return build(source + b'\n' + probe, filename)


prepare.build = scoped_build
sys.argv = ['prepare.py', 'combat-observe']
prepare.main()
(OUT / ('client%d' % index) / 'private/observer.nxs').write_bytes(
    (ROOT / 'dev-overrides/generated/script/game_hall/__init__.nxs').read_bytes())
