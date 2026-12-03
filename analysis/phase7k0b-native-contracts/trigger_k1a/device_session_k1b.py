"""Use the reviewed 7K-0 restoration helper with a fresh trigger-local private session."""
import importlib.util
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
import trigger_oracle_k1b as oracle


def helper():
    path = ROOT / 'analysis/phase7k0-kit-contract/live/device_session.py'
    spec = importlib.util.spec_from_file_location('trigger_device', path)
    device = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(device)
    device.PHASE = HERE
    device.LIVE = HERE / 'live'
    device.PRIVATE = oracle.PRIVATE
    device.PRIVATE.mkdir(parents=True, exist_ok=True)
    device.LIVE.mkdir(exist_ok=True)
    return device


if __name__ == '__main__':
    device = helper()
    mode = sys.argv[1]
    if mode == 'cleanup':
        assert len(sys.argv) == 3 and re.fullmatch('[a-z0-9-]+', sys.argv[2])
        device.cleanup(sys.argv[2])
    elif mode == 'pull':
        assert not oracle.CAPTURE.exists()
        device.adb('pull', device.DOCS + '/' + oracle.CAPTURE_NAME, oracle.CAPTURE)
    else:
        assert mode in ('backup', 'stage', 'launch')
        getattr(device, mode)()
