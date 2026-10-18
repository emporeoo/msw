"""Validate all 15 historical projections and record a separate review candidate."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
PHASE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from server.combat_gateway.tests.economy_oracle import assert_scenario, golden_module


def derive():
    base = ROOT / 'analysis/phase7g2a-match-runtime/checkpoints/prechange/traces.json'
    sealed = json.loads(base.read_text())
    names = [name for name, _ in golden_module().SCENARIOS]
    assert set(names) == set(sealed['scenarios']) and len(names) == 15
    cases = {name: assert_scenario(unittest.TestCase(), name, sealed['scenarios'][name]['sessions'])
             for name in names}
    return dict(phase='7G-2B', status='independently checked review candidate; Opus review pending',
                historical_seal_sha256=hashlib.sha256(base.read_bytes()).hexdigest(),
                cases=cases)


def encoded(record):
    return (json.dumps(record, indent=1, sort_keys=True) + '\n').encode()


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--out', type=Path, required=True)
    cli.add_argument('--compare', type=Path)
    args = cli.parse_args()
    out = args.out.resolve()
    assert out.is_relative_to(PHASE / 'continuation') and not out.exists()
    data = encoded(derive())
    if args.compare:
        assert data == args.compare.read_bytes(), 'rescoped replay is not deterministic'
    out.write_bytes(data)
    value = json.loads(data)
    print(json.dumps(dict(scenarios=len(value['cases']), frames=sum(len(s['frames'])
        for case in value['cases'].values() for s in case['sessions']),
        sha256=hashlib.sha256(data).hexdigest(), deterministic_with_compare=bool(args.compare))))
