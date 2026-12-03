"""Reuse reviewed reversible device IO with fresh phase-local backups."""
import argparse
import importlib.util
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
K0 = ROOT / 'analysis/phase7k0-kit-contract'


def helper(session):
    assert re.fullmatch('session[0-9]+', session)
    spec = importlib.util.spec_from_file_location('k0b_device', K0 / 'live/device_session.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.PHASE = HERE
    module.LIVE = HERE / 'live'
    module.PRIVATE = HERE / 'private' / session
    module.PRIVATE.mkdir(parents=True, exist_ok=True)
    module.LIVE.mkdir(exist_ok=True)
    return module


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=['backup', 'stage', 'launch', 'cleanup', 'pull'])
    parser.add_argument('session')
    parser.add_argument('label', nargs='?')
    args = parser.parse_args()
    device = helper(args.session)
    if args.mode == 'cleanup':
        assert args.label and re.fullmatch('[a-z0-9-]+', args.label)
        device.cleanup(args.label)
    elif args.mode == 'pull':
        assert args.label and re.fullmatch('phase7k0-b-[a-z0-9-]+[.]json', args.label)
        target = device.PRIVATE / args.label
        assert not target.exists()
        device.adb('pull', device.DOCS + '/' + args.label, target)
    else:
        getattr(device, args.mode)()
