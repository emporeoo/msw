"""Seal the Phase 7G-2B implementation and phase-owned tooling hashes.

Run after any intentional change to the phase's production files, data, extractor
or tests. The runner refuses to start when these pins drift.
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent

PATHS = (
    'server/combat_gateway/basic_attack.py',
    'server/combat_gateway/combat_damage.py',
    'server/combat_gateway/match_runtime.py',
    'server/combat_gateway/hero_attributes.py',
    'server/combat_gateway/match_economy.py',
    'server/combat_gateway/economy_data.json',
    'server/combat_gateway/tests/test_phase7g2b_economy.py',
    'analysis/phase7g2b-economy-leveling/extract_economy_data.py',
    'analysis/phase7g2b-economy-leveling/match_economy_data.json',
    'analysis/phase7g2b-economy-leveling/source_hashes.json',
    'analysis/phase7g2b-economy-leveling/golden_compare.py',
)


def main():
    rows = {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in PATHS}
    (OUT / 'implementation_hashes.json').write_text(json.dumps(rows, indent=1, sort_keys=True) + '\n')
    print(json.dumps(dict(pins=len(rows)), indent=1))


if __name__ == '__main__':
    main()
