"""7K-1A re-rooting of the reviewed 7K-0 reversible device helper (fresh phase-local backups)."""
import importlib.util
import os
from pathlib import Path
import re
import sys

LIVE = Path(__file__).resolve().parent
PHASE = LIVE.parent
ROOT = PHASE.parents[1]
SESSION = os.environ.get('PHASE7K0_SESSION', 'session1')
assert re.fullmatch('session[0-9]+', SESSION)
spec = importlib.util.spec_from_file_location('k1a_device', ROOT / 'analysis/phase7k0-kit-contract/live/device_session.py')
device = importlib.util.module_from_spec(spec)
spec.loader.exec_module(device)
device.LIVE, device.PHASE, device.PRIVATE = LIVE, PHASE, PHASE / 'private' / SESSION
device.PRIVATE.mkdir(parents=True, exist_ok=True)

if __name__ == '__main__':
    modes = dict(backup=device.backup, observer=device.observer, stage=device.stage,
                 launch=device.launch, cleanup=device.cleanup)
    if len(sys.argv) not in (2, 3) or sys.argv[1] not in modes:
        raise SystemExit('usage: device_session.py ' + '|'.join(modes) + ' [label]')
    if sys.argv[1] == 'cleanup':
        assert len(sys.argv) == 3 and re.fullmatch('[a-z0-9-]+', sys.argv[2])
        device.cleanup(sys.argv[2])
    else:
        modes[sys.argv[1]]()
