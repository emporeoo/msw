"""Reversible 7J-1 device oracle, hash-gated accepted 7J-0 lifecycle helper."""
import hashlib
import importlib.util
import os
from pathlib import Path

PHASE = Path(__file__).resolve().parent
ROOT = PHASE.parents[1]
PATTERN = ROOT / 'analysis/phase7j0-native-movement/movement_probe.py'
assert hashlib.sha256(PATTERN.read_bytes()).hexdigest() == '1228cece4139fc70db47b84b98bf20b24ac6d890d56ec52b4cabd0ec1c3037fa'
spec = importlib.util.spec_from_file_location('j1_device_pattern', PATTERN)
pattern = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pattern)
pattern.OUT = PHASE
pattern.PRIVATE = PHASE / 'private' / ('native-client' + os.environ.get('NATIVE_WAVE_RUN', '0'))
pattern.RESULT = 'phase7j1-movement.json'
pattern.ERROR = 'phase7j1-movement-error.txt'
# Bind the phase-local names in the accepted lifecycle without editing historical evidence.
source = PATTERN.read_text().replace('phase7j0-', 'phase7j1-').replace('PHASE7J0_', 'PHASE7J1_').replace("phase='7J-0'", "phase='7J-1'").replace("'probe_cleanup.json'", "'native_probe_cleanup.json'")
namespace = dict(pattern.__dict__)
exec(compile(source[source.index('def wait('):source.index('def main(')], str(PATTERN), 'exec'), namespace)
pattern.wait = namespace['wait']
pattern.cleanup = namespace['cleanup']

if __name__ == '__main__':
    pattern.main()
