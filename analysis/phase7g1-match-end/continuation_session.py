"""Reuse sealed project tools with fresh backup and evidence destinations."""
import hashlib
import json
from pathlib import Path
import re
import sys

OUT = Path(__file__).resolve().parent
mode = sys.argv[1]
assert mode in ('backup', 'prepare', 'stage', 'cleanup')
cycle = sys.argv[2] if len(sys.argv) > 2 else 'continuation'
assert re.fullmatch('[a-z0-9-]+', cycle)
name = 'prepare_observer.py' if mode == 'prepare' else 'device_session.py'
path = OUT / name
pins = json.loads((OUT / 'checkpoints/continuation-preflight.json').read_text())['verified_manifest']
assert hashlib.sha256(path.read_bytes()).hexdigest() == pins['analysis/phase7g1-match-end/' + name]
source = path.read_text()
assert source.count('private/client0') == (2 if mode == 'prepare' else 1)
source = source.replace('private/client0', 'private/client0-' + cycle)
source = source.replace("'device_integrity.json'", repr('device_integrity-' + cycle + '.json'))
source = source.replace("'observer_hashes.json'", repr('observer_hashes-' + cycle + '.json'))
sys.argv = [str(path), mode]
exec(compile(source, str(path), 'exec'), {'__name__': '__main__', '__file__': str(path)})
